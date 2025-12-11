#!/usr/bin/env python3
"""
Simulated live monitor that *keeps only* the target frequencies (suppress everything else)
and visualizes original vs processed (target-only) streams live.

Key behavior changes from previous:
 - Default sample rate increased (20e6) and processing FFT block size increased (proc_size=16384)
   for much better frequency resolution.
 - The flow cycles the display center across the three *target centers* (400 Hz, 2.4 GHz, 5 GHz)
   so each target is brought into band sequentially (you cannot simultaneously observe widely
   separated GHz bands in a single narrowband capture).
 - The processing block now **zeros all FFT bins except those within a small passband
   around the target frequencies** (i.e., keep only targets).
 - The GUI provides a slider to set the passband half-width (how wide around each target to keep)
   and a checkbox to enable/disable target-only suppression (so you can compare pre/post).

Run: python3 sim_keep_targets.py
Requires: gnuradio, PyQt5, numpy, sip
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

# Processing block: keep-only-targets (frequency-domain windowing)
class KeepTargetsProcessor(gr.sync_block):
    def __init__(self, samp_rate, center_freq, proc_size=16384, passband_halfwidth=1000.0, peak_db_thresh=6.0):
        gr.sync_block.__init__(self, name="KeepTargetsProcessor",
                               in_sig=[np.complex64],
                               out_sig=[np.complex64])
        self.samp_rate = float(samp_rate)
        self.center_freq = float(center_freq)
        self.proc_size = int(proc_size)
        self.passband_halfwidth = float(passband_halfwidth)  # Hz: half-width around each target to keep
        self.peak_db_thresh = float(peak_db_thresh)
        self.enable = True

        # Targets (absolute frequencies in Hz)
        self.targets = [400.0, 2.4e9, 5.0e9]

        # buffer
        self._buf = np.zeros(self.proc_size, dtype=np.complex64)
        self._pos = 0

    def set_center_freq(self, cf):
        self.center_freq = float(cf)

    def set_passband_halfwidth(self, hw):
        self.passband_halfwidth = float(hw)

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
                # process buffer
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

        # passthrough remaining tail samples (not yet processed)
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

        # window + FFT
        win = np.hanning(self.proc_size)
        X = np.fft.fftshift(np.fft.fft(block * win, self.proc_size))
        mag = 20.0 * np.log10(np.abs(X) + 1e-12)

        # frequency axis (absolute)
        freqs = np.fft.fftshift(np.fft.fftfreq(self.proc_size, d=1.0/self.samp_rate)) + self.center_freq

        # Build mask: zero everything except small passbands around targets (only those targets that are in-band)
        mask = np.zeros_like(X, dtype=bool)
        half = self.passband_halfwidth
        for t in self.targets:
            # keep target only if it's inside current digitized band
            if abs(t - self.center_freq) <= (self.samp_rate / 2.0):
                region = np.abs(freqs - t) <= half
                mask = mask | region  # keep these bins

        # If mask empty (none of the targets in band), keep nothing (all zeros) — processed output will be near zero
        X_kept = X * mask

        # inverse FFT back to time domain
        x_kept = np.fft.ifft(np.fft.ifftshift(X_kept))
        return x_kept.astype(np.complex64)

# Main GUI + flowgraph
class SimKeepTargets(gr.top_block, Qt.QWidget):
    def __init__(self,
                 BW=40e6,           # display bandwidth
                 samp_rate=20e6,    # increased sample rate for better resolution
                 freq=2.4e9):
        gr.top_block.__init__(self, "SimKeepTargets", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("Sim: Keep Targets (400Hz, 2.4GHz, 5GHz)")
        qtgui.util.check_set_qss()

        # Layout
        self.layout = Qt.QVBoxLayout()
        self.setLayout(self.layout)

        # Controls: enable suppression and passband width (half-width in Hz)
        ctl = Qt.QHBoxLayout()
        self.layout.addLayout(ctl)
        self.chk_enable = QtWidgets.QCheckBox("Enable target-only suppression")
        self.chk_enable.setChecked(True)
        ctl.addWidget(self.chk_enable)
        ctl.addStretch(1)
        ctl.addWidget(QtWidgets.QLabel("Passband half-width (Hz):"))
        self.pb_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.pb_slider.setMinimum(50)
        self.pb_slider.setMaximum(2000000)  # up to 2 MHz half-width
        self.pb_slider.setValue(2000)       # default 2 kHz half-width
        ctl.addWidget(self.pb_slider)
        self.pb_label = QtWidgets.QLabel("2000")
        ctl.addWidget(self.pb_label)

        # Parameters
        self.BW = float(BW)
        self.samp_rate = float(samp_rate)
        self.center = float(freq)

        # Two sinks: original and processed
        self.qt_pre = qtgui.sink_c(2048, window.WIN_BLACKMAN_hARRIS, self.center, self.BW,
                                   "Original (live)", True, True, True, True, None)
        self.qt_pre.set_update_time(0.1)
        self.win_pre = sip.wrapinstance(self.qt_pre.qwidget(), Qt.QWidget)

        self.qt_post = qtgui.sink_c(2048, window.WIN_BLACKMAN_hARRIS, self.center, self.BW,
                                    "Targets-only (processed)", True, True, True, True, None)
        self.qt_post.set_update_time(0.1)
        self.win_post = sip.wrapinstance(self.qt_post.qwidget(), Qt.QWidget)

        # arrange sinks horizontally
        sinks_layout = Qt.QHBoxLayout()
        sinks_layout.addWidget(self.win_pre)
        sinks_layout.addWidget(self.win_post)
        self.layout.addLayout(sinks_layout)

        # Simulated signal:
        # - many random narrowband interferers across the band
        # - one strong "target" tone placed at center (so when center hops to a target, that target appears)
        num_interferers = 40
        self.interferers = []
        for i in range(num_interferers):
            # choose random rel offset within +/- BW/2
            offset = random.uniform(-self.BW/2.0, self.BW/2.0)
            # create a tone block for that offset
            src = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, offset, random.uniform(0.05, 0.3), 0)
            self.interferers.append(src)

        # strong "target" tone generator (we will always place at REL 0 so the currently selected center corresponds to the target)
        self.target_tone = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, 0.0, 1.0, 0)

        # noise and shaping
        self.noise_src = analog.noise_source_c(analog.GR_GAUSSIAN, 0.5, 0)
        self.low_pass = filter.fir_filter_ccf(1, firdes.low_pass(1, self.samp_rate, (self.samp_rate/2.0)*(0.9), (self.samp_rate/12.0),
                                                                  window.WIN_HAMMING, 6.76))

        # adder: sum noise + interferers + target tone
        self.adder = blocks.add_cc()
        # multiply const to control target amplitude (so target stands out)
        self.tgt_gain = blocks.multiply_const_cc(1.0)

        # processor: keep targets only (large proc_size for resolution)
        proc_size = 16384
        self.processor = KeepTargetsProcessor(self.samp_rate, self.center, proc_size=proc_size,
                                              passband_halfwidth=float(self.pb_slider.value()), peak_db_thresh=6.0)

        # connections:
        # connect noise -> lowpass -> adder input 0
        self.connect(self.noise_src, (self.low_pass, 0))
        self.connect((self.low_pass, 0), (self.adder, 0))
        # connect interferers into adder inputs 1..N
        for idx, src in enumerate(self.interferers):
            self.connect(src, (self.adder, idx+1))
        # connect target tone through gain into adder (last port)
        self.connect(self.target_tone, (self.tgt_gain, 0))
        self.connect((self.tgt_gain, 0), (self.adder, len(self.interferers)+1))

        # tee: adder -> pre sink + processor -> post sink
        self.connect((self.adder, 0), (self.qt_pre, 0))
        self.connect((self.adder, 0), (self.processor, 0))
        self.connect((self.processor, 0), (self.qt_post, 0))

        # center-hopping: cycle centers across targets so each appears in band
        # We set center list to the targets so target tone (at rel 0) corresponds to each target absolute frequency
        self.center_freqs = [400.0, 2.4e9, 5.0e9]
        self.bandwidth = self.BW
        self.hop_timer = QtCore.QTimer()
        self.hop_timer.timeout.connect(self.hop_center)
        self.hop_timer.start(4000)  # hop every 4 seconds

        # GUI handlers
        self.chk_enable.stateChanged.connect(self._on_enable_changed)
        self.pb_slider.valueChanged.connect(self._on_pb_slider)
        # small UI timer to keep sinks updating
        self.ui_timer = QtCore.QTimer()
        self.ui_timer.start(200)
        self.ui_timer.timeout.connect(lambda: None)

    def _on_enable_changed(self, st):
        en = (st == QtCore.Qt.Checked)
        self.processor.set_enable(en)
        print("Target-only suppression enabled:", en)

    def _on_pb_slider(self, v):
        self.pb_label.setText(str(v))
        self.processor.set_passband_halfwidth(float(v))

    def hop_center(self):
        new_center = float(random.choice(self.center_freqs))
        self.center = new_center
        # update displays' center and processor center
        self.qt_pre.set_frequency_range(self.center, self.bandwidth)
        self.qt_post.set_frequency_range(self.center, self.bandwidth)
        self.processor.set_center_freq(self.center)
        print(f"[hop] center set to {int(self.center)} Hz")

    def closeEvent(self, ev):
        self.stop()
        self.wait()
        ev.accept()

def main():
    parser = ArgumentParser()
    parser.add_argument("--freq", type=float, default=2.4e9)
    parser.add_argument("--samp", type=float, default=20e6)
    parser.add_argument("--bw", type=float, default=40e6)
    args = parser.parse_args()

    if StrictVersion("4.5.0") <= StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
        style = gr.prefs().get_string('qtgui', 'style', 'raster')
        Qt.QApplication.setGraphicsSystem(style)

    app = Qt.QApplication(sys.argv)
    tb = SimKeepTargets(BW=args.bw, samp_rate=args.samp, freq=args.freq)
    tb.start()
    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop(); tb.wait(); app.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    app.exec_()

if __name__ == "__main__":
    main()
