#!/usr/bin/env python3
"""
sim_sweep_no_ui_detection.py

Simulated sweep with fixed targets (400 Hz, 2.4 GHz, 5 GHz).
UI simplified: removed focus-target buttons and detection display.
Still provides:
  - original RX spectrum (left/top)
  - processed spectrum (right/bottom)
  - controls: Enable processing, Mode (keep/notch), Half-width slider
  - automatic center hopping across the three fixed targets
"""

from packaging.version import Version as StrictVersion
from PyQt5 import Qt, QtCore, QtWidgets
from gnuradio import qtgui, analog, filter, blocks, gr
from gnuradio.filter import firdes
from gnuradio.fft import window
import sip
import numpy as np
import sys, time, random, signal

# ----- FFT-based processor block (unchanged behavior) -----
class FFTProcessor(gr.sync_block):
    def __init__(self, samp_rate, center_freq, proc_size=16384, half_bw=2000.0, targets=None, mode='keep', peak_db_thresh=6.0):
        gr.sync_block.__init__(self, name="FFTProcessor", in_sig=[np.complex64], out_sig=[np.complex64])
        self.samp_rate = float(samp_rate)
        self.center_freq = float(center_freq)
        self.proc_size = int(proc_size)
        self.half_bw = float(half_bw)
        self.targets = targets if targets is not None else [400.0, 2.4e9, 5.0e9]
        self.mode = mode
        self.peak_db_thresh = float(peak_db_thresh)
        self.enable = True

        self._buf = np.zeros(self.proc_size, dtype=np.complex64)
        self._pos = 0

        # keep last_detected internally (no UI polling in this version)
        self.last_detected = []
        self._last_detect_time = 0.0

    def set_center_freq(self, cf):
        self.center_freq = float(cf)

    def set_half_bw(self, hw):
        self.half_bw = float(hw)

    def set_mode(self, m):
        assert m in ('keep','notch')
        self.mode = m

    def set_targets(self, tlist):
        self.targets = list(tlist)

    def set_enable(self, en):
        self.enable = bool(en)

    def work(self, input_items, output_items):
        inp = input_items[0]
        out = output_items[0]
        n_in = len(inp)
        written = 0
        idx = 0
        while idx < n_in:
            to_copy = min(n_in - idx, self.proc_size - self._pos)
            self._buf[self._pos:self._pos+to_copy] = inp[idx:idx+to_copy]
            self._pos += to_copy
            idx += to_copy
            if self._pos == self.proc_size:
                proc = self._process_block(self._buf.copy())
                end = written + self.proc_size
                if end <= len(out):
                    out[written:end] = proc
                    written = end
                else:
                    can = len(out) - written
                    if can > 0:
                        out[written:written+can] = proc[:can]
                        written += can
                    break
                self._pos = 0

        tail = n_in - (idx - (self._pos))
        if tail > 0 and written < len(out):
            tail_samples = inp[-tail:]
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

        win = np.hanning(self.proc_size)
        X = np.fft.fftshift(np.fft.fft(block * win, self.proc_size))
        mag = 20.0 * np.log10(np.abs(X) + 1e-12)
        freqs = np.fft.fftshift(np.fft.fftfreq(self.proc_size, d=1.0/self.samp_rate)) + self.center_freq

        # simple detection done internally (kept for logging or future use)
        med = np.median(mag)
        thresh = med + self.peak_db_thresh
        detected = []
        for k in range(1, len(mag)-1):
            if mag[k] > mag[k-1] and mag[k] > mag[k+1] and mag[k] > thresh:
                detected.append((freqs[k], mag[k]))

        # classify internally (no UI display)
        classified = []
        tol = max(self.half_bw, 100.0)
        for f,p in detected:
            best_t = None
            best_d = None
            for t in self.targets:
                d = abs(f - t)
                if best_d is None or d < best_d:
                    best_d = d
                    best_t = t
            if best_d is not None and best_d <= tol:
                classified.append((f,p,best_t))
            else:
                classified.append((f,p,None))

        now = time.time()
        if classified and (now - self._last_detect_time) > 0.4:
            self.last_detected = classified
            self._last_detect_time = now
            # optional lightweight console logging for visibility
            # print(f"[FFTProcessor] classified: {[(int(f), p, t) for (f,p,t) in classified]}")

        # build mask
        if self.mode == 'keep':
            mask = np.zeros_like(X, dtype=bool)
            for t in self.targets:
                if abs(t - self.center_freq) <= (self.samp_rate/2.0):
                    region = np.abs(freqs - t) <= self.half_bw
                    mask = mask | region
            X_proc = X * mask
        else:
            mask = np.ones_like(X, dtype=bool)
            for t in self.targets:
                if abs(t - self.center_freq) <= (self.samp_rate/2.0):
                    region = np.abs(freqs - t) <= self.half_bw
                    mask[region] = False
            X_proc = X * mask

        x_out = np.fft.ifft(np.fft.ifftshift(X_proc))
        return x_out.astype(np.complex64)


# ----- Simulated flowgraph + simplified UI (no detection/focus UI) -----
class SimSweepNoUIDetect(gr.top_block, Qt.QWidget):
    def __init__(self, samp_rate=2e6, bw=2e6, proc_size=16384):
        gr.top_block.__init__(self, "SimSweepNoUIDetect", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("Sim Sweep (Fixed Targets, No UI Detection)")
        qtgui.util.check_set_qss()

        self.layout = Qt.QVBoxLayout()
        self.setLayout(self.layout)

        # Controls row: only processing, mode and half-width slider
        ctrl = Qt.QHBoxLayout()
        self.layout.addLayout(ctrl)

        self.chk_proc = QtWidgets.QCheckBox("Enable processing")
        self.chk_proc.setChecked(True)
        ctrl.addWidget(self.chk_proc)

        ctrl.addWidget(QtWidgets.QLabel("Mode:"))
        self.mode_combo = QtWidgets.QComboBox()
        self.mode_combo.addItems(["keep","notch"])
        ctrl.addWidget(self.mode_combo)

        ctrl.addWidget(QtWidgets.QLabel("Half-width (Hz):"))
        self.hw_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.hw_slider.setMinimum(50)
        self.hw_slider.setMaximum(int(samp_rate/2))
        self.hw_slider.setValue(2000)
        self.hw_slider.setFixedWidth(200)
        ctrl.addWidget(self.hw_slider)
        self.hw_label = QtWidgets.QLabel(str(self.hw_slider.value()))
        ctrl.addWidget(self.hw_label)

        # parameters
        self.samp_rate = float(samp_rate)
        self.bandwidth = float(bw)
        self.proc_size = int(proc_size)

        # Two QT sinks: original and processed
        self.rx_sink = qtgui.sink_c(2048, window.WIN_BLACKMAN_hARRIS, 2.425e9, self.bandwidth, "Original (RX)", True, True, True, True, None)
        self.rx_sink.set_update_time(0.08)
        self.rx_widget = sip.wrapinstance(self.rx_sink.qwidget(), Qt.QWidget)
        self.layout.addWidget(self.rx_widget)

        self.proc_sink = qtgui.sink_c(2048, window.WIN_BLACKMAN_hARRIS, 2.425e9, self.bandwidth, "Processed (post-FFT)", True, True, True, True, None)
        self.proc_sink.set_update_time(0.08)
        self.proc_widget = sip.wrapinstance(self.proc_sink.qwidget(), Qt.QWidget)
        self.layout.addWidget(self.proc_widget)

        # simulated RX: interferers + noise + target tone at rel 0
        num_interferers = 40
        self.interferers = []
        for _ in range(num_interferers):
            offset = random.uniform(-self.bandwidth/2.0, self.bandwidth/2.0)
            amp = random.uniform(0.02, 0.25)
            src = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, offset, amp, 0)
            self.interferers.append(src)

        self.noise_src = analog.noise_source_c(analog.GR_GAUSSIAN, 0.4, 0)
        self.low_pass = filter.fir_filter_ccf(1, firdes.low_pass(1, self.samp_rate, self.samp_rate*0.45, self.samp_rate/12.0, window.WIN_HAMMING, 6.76))

        self.target_tone = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, 0.0, 1.0, 0)
        self.target_gain = blocks.multiply_const_cc(2.0)
        self.adder = blocks.add_cc()

        self.connect(self.noise_src, (self.low_pass, 0))
        self.connect((self.low_pass, 0), (self.adder, 0))
        for idx, src in enumerate(self.interferers):
            self.connect(src, (self.adder, idx+1))
        self.connect(self.target_tone, (self.target_gain, 0))
        self.connect((self.target_gain, 0), (self.adder, len(self.interferers)+1))

        # fixed targets
        self.targets = [400.0, 2.4e9, 5.0e9]

        # FFT processor with fixed targets
        self.processor = FFTProcessor(self.samp_rate, 2.425e9, proc_size=self.proc_size, half_bw=float(self.hw_slider.value()), targets=self.targets, mode=self.mode_combo.currentText(), peak_db_thresh=6.0)

        # connections
        self.connect((self.adder, 0), (self.rx_sink, 0))
        self.connect((self.adder, 0), (self.processor, 0))
        self.connect((self.processor, 0), (self.proc_sink, 0))

        # hopping centers across the three targets
        self.center_list = self.targets.copy()
        self.current_center = 2.4e9
        self.hop_timer = QtCore.QTimer()
        self.hop_timer.timeout.connect(self._hop_center)
        self.hop_timer.start(4000)

        # UI wiring (simplified)
        self.hw_slider.valueChanged.connect(self._on_hw_changed)
        self.chk_proc.stateChanged.connect(self._on_proc_changed)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)

        # small UI keepalive timer
        self.ui_timer = QtCore.QTimer()
        self.ui_timer.start(200)
        self.ui_timer.timeout.connect(lambda: None)

    # UI callbacks
    def _on_hw_changed(self, v):
        self.hw_label.setText(str(v))
        self.processor.set_half_bw(float(v))

    def _on_proc_changed(self, st):
        self.processor.set_enable(st == QtCore.Qt.Checked)

    def _on_mode_changed(self, idx):
        self.processor.set_mode(self.mode_combo.currentText())

    def _hop_center(self):
        self.current_center = float(random.choice(self.center_list))
        self.rx_sink.set_frequency_range(self.current_center, self.bandwidth)
        self.proc_sink.set_frequency_range(self.current_center, self.bandwidth)
        self.processor.set_center_freq(self.current_center)
        # optional console feedback:
        # print(f"[hop] center set to {int(self.current_center)} Hz")

    def closeEvent(self, ev):
        self.stop(); self.wait(); ev.accept()


def main():
    if StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
        pass
    app = QtWidgets.QApplication(sys.argv)
    tb = SimSweepNoUIDetect(samp_rate=2e6, bw=2e6, proc_size=16384)
    tb.start()
    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop(); tb.wait(); app.quit()
    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    app.exec_()


if __name__ == "__main__":
    main()
