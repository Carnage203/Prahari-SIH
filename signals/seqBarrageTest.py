#!/usr/bin/env python3
"""
sim_barrage_fft_clean.py

Fully simulated: original vs processed (keep/notch) live visualization.

Usage:
  python3 sim_barrage_fft_clean.py
Requires:
  - GNU Radio with qtgui (gnuradio-qtgui)
  - PyQt5
  - numpy, sip
"""

import sys, signal, random, time
from argparse import ArgumentParser
from packaging.version import Version as StrictVersion
from PyQt5 import Qt, QtCore, QtWidgets
from gnuradio import qtgui, analog, filter, blocks, gr
from gnuradio.filter import firdes
from gnuradio.fft import window
import sip
import numpy as np

# --- FFT processor block (block-wise) ---
class FFTProcessor(gr.sync_block):
    def __init__(self, samp_rate, center_freq, proc_size=16384, half_bw=2000.0, mode='keep', targets=None, peak_db_thresh=6.0):
        gr.sync_block.__init__(self, name="FFTProcessor",
                               in_sig=[np.complex64],
                               out_sig=[np.complex64])
        self.samp_rate = float(samp_rate)
        self.center_freq = float(center_freq)
        self.proc_size = int(proc_size)
        self.half_bw = float(half_bw)
        self.mode = mode          # 'keep' or 'notch'
        self.enable = True
        self.peak_db_thresh = float(peak_db_thresh)
        self.targets = targets if targets is not None else [400.0, 2.4e9, 5.0e9]

        self._buf = np.zeros(self.proc_size, dtype=np.complex64)
        self._pos = 0

    def set_center_freq(self, cf):
        self.center_freq = float(cf)

    def set_half_bw(self, hb):
        self.half_bw = float(hb)

    def set_mode(self, m):
        assert m in ('keep', 'notch')
        self.mode = m

    def set_enable(self, en):
        self.enable = bool(en)

    def work(self, input_items, output_items):
        in0 = input_items[0]
        out = output_items[0]
        n_in = len(in0)
        written = 0
        i = 0
        while i < n_in:
            to_copy = min(n_in - i, self.proc_size - self._pos)
            self._buf[self._pos:self._pos + to_copy] = in0[i:i + to_copy]
            self._pos += to_copy
            i += to_copy

            if self._pos == self.proc_size:
                processed = self._process_block(self._buf.copy())
                end = written + self.proc_size
                if end <= len(out):
                    out[written:end] = processed
                    written = end
                else:
                    can = len(out) - written
                    if can > 0:
                        out[written:written+can] = processed[:can]
                        written += can
                    break
                self._pos = 0

        # passthrough remaining tail (unprocessed) samples to output if space
        tail = n_in - (i - (self._pos))
        if tail > 0 and written < len(out):
            tail_samples = in0[-tail:]
            can = min(len(out) - written, tail)
            out[written:written+can] = tail_samples[:can]
            written += can

        if written < len(out):
            out[written:] = 0+0j
            written = len(out)
        return written

    def _process_block(self, block):
        if not self.enable:
            return block.astype(np.complex64)

        # window and FFT
        win = np.hanning(self.proc_size)
        X = np.fft.fftshift(np.fft.fft(block * win, self.proc_size))
        mag = 20.0 * np.log10(np.abs(X) + 1e-12)
        freqs = np.fft.fftshift(np.fft.fftfreq(self.proc_size, d=1.0/self.samp_rate)) + self.center_freq

        # Build mask depending on mode
        if self.mode == 'keep':
            mask = np.zeros_like(X, dtype=bool)
            for t in self.targets:
                if abs(t - self.center_freq) <= (self.samp_rate / 2.0):
                    region = np.abs(freqs - t) <= self.half_bw
                    mask = mask | region
            X_proc = X * mask
        else:  # notch - zero bins near targets
            mask = np.ones_like(X, dtype=bool)
            for t in self.targets:
                if abs(t - self.center_freq) <= (self.samp_rate / 2.0):
                    region = np.abs(freqs - t) <= self.half_bw
                    mask[region] = False
            X_proc = X * mask

        # Print detections near targets for visibility
        med = np.median(mag)
        thresh = med + self.peak_db_thresh
        for k in range(1, len(mag)-1):
            if mag[k] > mag[k-1] and mag[k] > mag[k+1] and mag[k] > thresh:
                fdet = freqs[k]
                for t in self.targets:
                    if abs(fdet - t) <= max(self.half_bw, 100.0):
                        print(f"[{time.strftime('%H:%M:%S')}] Detected {int(fdet)} Hz ~ target {int(t)} dB {mag[k]:.1f}")

        x_proc = np.fft.ifft(np.fft.ifftshift(X_proc))
        return x_proc.astype(np.complex64)

# --- Main simulated GUI + flowgraph ---
class SimBarrageFFTClean(gr.top_block, Qt.QWidget):
    def __init__(self, BW=40e6, samp_rate=20e6, freq=2.4e9):
        gr.top_block.__init__(self, "SimBarrageFFTClean", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("SimBarrage FFT (Keep/Notch) - Simulated")
        qtgui.util.check_set_qss()

        # layout
        self.layout = Qt.QVBoxLayout()
        self.setLayout(self.layout)

        # top controls
        ctl = Qt.QHBoxLayout()
        self.layout.addLayout(ctl)
        self.chk_enable = QtWidgets.QCheckBox("Enable processing")
        self.chk_enable.setChecked(True)
        ctl.addWidget(self.chk_enable)
        ctl.addStretch(1)
        ctl.addWidget(QtWidgets.QLabel("Mode"))
        self.mode_combo = QtWidgets.QComboBox()
        self.mode_combo.addItems(["keep", "notch"])
        ctl.addWidget(self.mode_combo)
        ctl.addWidget(QtWidgets.QLabel("Half-width (Hz)"))
        self.hw_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.hw_slider.setMinimum(50)
        self.hw_slider.setMaximum(int(samp_rate/2))
        self.hw_slider.setValue(2000)
        ctl.addWidget(self.hw_slider)
        self.hw_label = QtWidgets.QLabel(str(self.hw_slider.value()))
        ctl.addWidget(self.hw_label)

        # parameters
        self.BW = float(BW)
        self.samp_rate = float(samp_rate)
        self.center = float(freq)

        # sinks
        self.qt_pre = qtgui.sink_c(2048, window.WIN_BLACKMAN_hARRIS, self.center, self.BW, "Original (live)", True, True, True, True, None)
        self.qt_pre.set_update_time(0.08)
        win_pre = sip.wrapinstance(self.qt_pre.qwidget(), Qt.QWidget)
        self.layout.addWidget(win_pre)

        self.qt_post = qtgui.sink_c(2048, window.WIN_BLACKMAN_hARRIS, self.center, self.BW, "Processed (live)", True, True, True, True, None)
        self.qt_post.set_update_time(0.08)
        win_post = sip.wrapinstance(self.qt_post.qwidget(), Qt.QWidget)
        self.layout.addWidget(win_post)

        # signal generation: many interferers + one target tone (target placed at rel 0)
        num_interferers = 60
        self.interferers = []
        for _ in range(num_interferers):
            offset = random.uniform(-self.BW/2.0, self.BW/2.0)
            amp = random.uniform(0.02, 0.25)
            src = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, offset, amp, 0)
            self.interferers.append(src)

        self.noise_src = analog.noise_source_c(analog.GR_GAUSSIAN, 0.4, 0)
        self.low_pass = filter.fir_filter_ccf(1, firdes.low_pass(1, self.samp_rate, self.samp_rate*0.45, self.samp_rate/12.0, window.WIN_HAMMING, 6.76))

        self.target_tone = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, 0.0, 1.0, 0)
        self.target_gain = blocks.multiply_const_cc(1.0)
        self.adder = blocks.add_cc()

        # connect sources into adder
        self.connect(self.noise_src, (self.low_pass, 0))
        self.connect((self.low_pass, 0), (self.adder, 0))
        for idx, src in enumerate(self.interferers):
            self.connect(src, (self.adder, idx+1))
        self.connect(self.target_tone, (self.target_gain, 0))
        self.connect((self.target_gain, 0), (self.adder, len(self.interferers)+1))

        # processor
        proc_size = 16384
        self.processor = FFTProcessor(self.samp_rate, self.center, proc_size=proc_size, half_bw=float(self.hw_slider.value()),
                                      mode=self.mode_combo.currentText(), targets=[400.0, 2.4e9, 5.0e9], peak_db_thresh=6.0)

        # connections: adder -> pre sink; adder -> processor -> post sink
        self.connect((self.adder, 0), (self.qt_pre, 0))
        self.connect((self.adder, 0), (self.processor, 0))
        self.connect((self.processor, 0), (self.qt_post, 0))

        # hop center across the target centers so target tone at rel 0 corresponds to each target
        self.center_freqs = [400.0, 2.4e9, 5.0e9]
        self.bandwidth = self.BW
        self.hop_timer = QtCore.QTimer()
        self.hop_timer.timeout.connect(self.hop_center)
        self.hop_timer.start(4000)

        # GUI callbacks
        self.chk_enable.stateChanged.connect(self._on_enable_changed)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self.hw_slider.valueChanged.connect(self._on_hw_changed)

        # UI keepalive
        self.ui_timer = QtCore.QTimer()
        self.ui_timer.start(200)
        self.ui_timer.timeout.connect(lambda: None)

    def _on_enable_changed(self, st):
        en = (st == QtCore.Qt.Checked)
        self.processor.set_enable(en)
        print("Processing enabled:", en)

    def _on_mode_changed(self, idx):
        mode = self.mode_combo.currentText()
        self.processor.set_mode(mode)
        print("Mode set to", mode)

    def _on_hw_changed(self, v):
        self.hw_label.setText(str(v))
        self.processor.set_half_bw(float(v))

    def hop_center(self):
        newc = float(random.choice(self.center_freqs))
        self.center = newc
        self.qt_pre.set_frequency_range(self.center, self.bandwidth)
        self.qt_post.set_frequency_range(self.center, self.bandwidth)
        self.processor.set_center_freq(self.center)
        print(f"[hop] center set to {int(self.center)} Hz")

    def closeEvent(self, ev):
        self.stop()
        self.wait()
        ev.accept()

def argument_parser():
    p = ArgumentParser()
    p.add_argument("--freq", type=float, default=2.4e9)
    p.add_argument("--samp", type=float, default=20e6)
    p.add_argument("--bw", type=float, default=40e6)
    return p

def main():
    args = argument_parser().parse_args()
    if StrictVersion("4.5.0") <= StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
        style = gr.prefs().get_string('qtgui', 'style', 'raster')
        Qt.QApplication.setGraphicsSystem(style)

    app = Qt.QApplication(sys.argv)
    tb = SimBarrageFFTClean(BW=args.bw, samp_rate=args.samp, freq=args.freq)
    tb.start()
    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop(); tb.wait(); app.quit()
    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    app.exec_()

if __name__ == "__main__":
    main()
