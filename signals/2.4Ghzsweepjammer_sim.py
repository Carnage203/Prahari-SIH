#!/usr/bin/env python3
"""
Simulated Sweep Jammer (GUI-only)

This is a hardware-free variant of `2.4GhzBandsweepjamming.py` that uses
simulated blocks (VCO driven by a saw wave) and a `qtgui.sink_c` to
visualize the sweeping output. Useful for testing and demo without a
PlutoSDR or FMComms2 device.

Run: python sweepjammer_sim.py
Requires: gnuradio, PyQt5, sip
"""

from packaging.version import Version as StrictVersion
from PyQt5 import Qt
from PyQt5 import QtCore, QtWidgets
from gnuradio import qtgui
from gnuradio import analog
from gnuradio import blocks
from gnuradio import gr
from gnuradio.fft import window
import sys
import signal
import sip
from argparse import ArgumentParser
import numpy as np
import random


class SweepJammerSim(gr.top_block, Qt.QWidget):
    def __init__(self, samp_rate=1000000, start_freq=2410000000, stop_freq=2475000000,
                 step_freq=2000000, bandwidth=20000000, hop_ms=1000):
        gr.top_block.__init__(self, "Sweep jammer (sim)", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("Sweep jammer (sim)")
        qtgui.util.check_set_qss()

        # UI layout
        self.top_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_layout)

        # Parameters
        self.samp_rate = float(samp_rate)
        self.start_freq = float(start_freq)
        self.stop_freq = float(stop_freq)
        self.step_freq = float(step_freq)
        self.bandwidth = float(bandwidth)
        self.current_freq = float(self.start_freq)

        # Controls: enable suppression and passband width (half-width in Hz)
        ctl = Qt.QHBoxLayout()
        self.top_layout.addLayout(ctl)
        self.chk_enable = QtWidgets.QCheckBox("Enable target-only suppression")
        self.chk_enable.setChecked(True)
        ctl.addWidget(self.chk_enable)
        ctl.addStretch(1)
        ctl.addWidget(QtWidgets.QLabel("Passband half-width (Hz):"))
        self.pb_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.pb_slider.setMinimum(50)
        self.pb_slider.setMaximum(2000000)
        self.pb_slider.setValue(2000)
        ctl.addWidget(self.pb_slider)
        self.pb_label = QtWidgets.QLabel("2000")
        ctl.addWidget(self.pb_label)
        ctl.addSpacing(12)
        # Checkbox to include 5 GHz target
        self.chk_5ghz = QtWidgets.QCheckBox("Include 5 GHz target")
        self.chk_5ghz.setChecked(True)
        ctl.addWidget(self.chk_5ghz)
        ctl.addStretch(1)

        # Transition width slider for smooth mask (Hz)
        self.trans_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.trans_slider.setMinimum(0)
        self.trans_slider.setMaximum(2000000)
        self.trans_slider.setValue(2000)
        ctl.addWidget(QtWidgets.QLabel("Mask transition (Hz):"))
        ctl.addWidget(self.trans_slider)
        self.trans_label = QtWidgets.QLabel("2000")
        ctl.addWidget(self.trans_label)

        # Two QT GUI sinks: original (left) and processed (right)
        self.qt_pre = qtgui.sink_c(1024, window.WIN_BLACKMAN_hARRIS, 0, int(self.samp_rate), "Original",
                                   True, True, True, True, None)
        self.qt_pre.set_update_time(0.1)
        self.win_pre = sip.wrapinstance(self.qt_pre.qwidget(), Qt.QWidget)

        self.qt_post = qtgui.sink_c(1024, window.WIN_BLACKMAN_hARRIS, 0, int(self.samp_rate), "Processed",
                                    True, True, True, True, None)
        self.qt_post.set_update_time(0.1)
        self.win_post = sip.wrapinstance(self.qt_post.qwidget(), Qt.QWidget)

        sinks_layout = Qt.QHBoxLayout()
        sinks_layout.addWidget(self.win_pre)
        sinks_layout.addWidget(self.win_post)
        self.top_layout.addLayout(sinks_layout)

        # Build a simple simulated wideband signal: sum of many tones + a target tone

        # Simulated sources: create interferers at absolute frequencies across the sweep range
        num_interferers = 40
        self.interferers = []
        self.interferer_freqs = []
        for i in range(num_interferers):
            # absolute frequency randomly across start..stop
            abs_f = random.uniform(self.start_freq, self.stop_freq)
            self.interferer_freqs.append(abs_f)
            # create baseband source whose frequency = abs_f - current_center
            rel = abs_f - self.current_freq
            amp = 0.05 + 0.005 * (i % 5)
            src = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, rel, amp, 0)
            self.interferers.append(src)

        # strong target tone (we keep it at absolute targets; the rel frequency updates when center hops)
        self.targets = [400.0, 2.4e9, 5.0e9]
        # start with target tone for the initial center (will be updated on hop)
        self.target_abs = self.targets[1] if len(self.targets) > 1 else self.start_freq
        self.target_tone = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, self.target_abs - self.current_freq, 1.0, 0)

        # noise
        self.noise = analog.noise_source_c(analog.GR_GAUSSIAN, 0.2, 0)

        # adder to sum sources
        self.adder = blocks.add_cc()

        # Frequency-domain keep-targets processor (keeps only small passbands around targets)
        class KeepTargetsProcessor(gr.sync_block):
            def __init__(self, samp_rate, center_freq, proc_size=8192, passband_halfwidth=2000.0,
                         include_5ghz=True, transition_width=2000.0):
                gr.sync_block.__init__(self, name="KeepTargetsProcessor",
                                       in_sig=[np.complex64], out_sig=[np.complex64])
                self.samp_rate = float(samp_rate)
                self.center_freq = float(center_freq)
                self.proc_size = int(proc_size)
                self.passband_halfwidth = float(passband_halfwidth)
                self.targets = [400.0, 2.4e9]
                self.include_5ghz = bool(include_5ghz)
                if self.include_5ghz:
                    self.targets.append(5.0e9)
                self.transition_width = float(transition_width)
                self._buf = np.zeros(self.proc_size, dtype=np.complex64)
                self._pos = 0

            def set_include_5ghz(self, en: bool):
                self.include_5ghz = bool(en)
                self.targets = [400.0, 2.4e9]
                if self.include_5ghz:
                    self.targets.append(5.0e9)

            def set_transition_width(self, w):
                self.transition_width = float(w)

            def set_center_freq(self, cf):
                self.center_freq = float(cf)

            def set_passband_halfwidth(self, hw):
                self.passband_halfwidth = float(hw)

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
                # Use a smooth (cosine-tapered) mask around each target to avoid steep artifacts
                win = np.hanning(self.proc_size)
                X = np.fft.fftshift(np.fft.fft(block * win, self.proc_size))
                freqs = np.fft.fftshift(np.fft.fftfreq(self.proc_size, d=1.0/self.samp_rate)) + self.center_freq

                half = self.passband_halfwidth
                trans = max(0.0, float(self.transition_width))

                # float mask in [0,1]
                mask = np.zeros_like(X, dtype=np.float32)

                for t in self.targets:
                    # only consider target if it falls within current RF capture
                    if abs(t - self.center_freq) <= (self.samp_rate / 2.0):
                        d = np.abs(freqs - t)
                        # core (full pass)
                        core = d <= half
                        mask[core] = 1.0
                        if trans > 0.0:
                            # taper region between half and half+trans
                            taper_region = (d > half) & (d <= (half + trans))
                            # normalized position 0..pi over taper
                            x = (d[taper_region] - half) / trans
                            # cosine taper: goes from 1 -> 0
                            mask[taper_region] = np.maximum(mask[taper_region], 0.5 * (1.0 + np.cos(np.pi * x)))

                # apply float mask to complex spectrum
                X_kept = X * mask
                x_kept = np.fft.ifft(np.fft.ifftshift(X_kept))
                return x_kept.astype(np.complex64)

        # instantiate processor
        self.processor = KeepTargetsProcessor(self.samp_rate, self.current_freq, proc_size=8192,
                              passband_halfwidth=2000.0,
                              include_5ghz=self.chk_5ghz.isChecked(),
                              transition_width=float(self.trans_slider.value()))

        # Connect sources to adder
        self.connect(self.noise, (self.adder, 0))
        for idx, src in enumerate(self.interferers):
            self.connect(src, (self.adder, idx+1))
        self.connect(self.target_tone, (self.adder, len(self.interferers)+1))

        # tee: adder -> pre sink and processor -> post sink
        self.connect((self.adder, 0), (self.qt_pre, 0))
        self.connect((self.adder, 0), (self.processor, 0))
        self.connect((self.processor, 0), (self.qt_post, 0))

        # center-hopping: cycle centers across targets so each appears in band (like randBarrageTest)
        self.center_freqs = self.targets.copy()
        self.bandwidth = self.bandwidth if hasattr(self, 'bandwidth') else self.bandwidth
        self.hop_timer = QtCore.QTimer()
        self.hop_timer.timeout.connect(self.hop_center)
        self.hop_timer.start(int(hop_ms))

        # GUI handlers
        self.chk_enable.stateChanged.connect(self._on_enable_changed)
        self.pb_slider.valueChanged.connect(self._on_pb_slider)
        self.chk_5ghz.stateChanged.connect(self._on_5ghz_changed)
        self.trans_slider.valueChanged.connect(self._on_trans_slider)

        # set initial ranges
        self.update_qtgui_center(self.current_freq)
        # small UI timer to keep sinks updating
        self.ui_timer = QtCore.QTimer()
        self.ui_timer.start(200)
        self.ui_timer.timeout.connect(lambda: None)

    def _on_enable_changed(self, st):
        en = (st == QtCore.Qt.Checked)
        try:
            self.processor.set_enable(en)
        except Exception:
            pass

    def _on_pb_slider(self, v):
        self.pb_label.setText(str(v))
        try:
            self.processor.set_passband_halfwidth(float(v))
        except Exception:
            pass

    def hop_center(self):
        # pick next center among target centers
        new_center = float(random.choice(self.center_freqs))
        self.current_freq = new_center
        # update displays' center and processor center
        try:
            self.qt_pre.set_frequency_range(self.current_freq, self.bandwidth)
            self.qt_post.set_frequency_range(self.current_freq, self.bandwidth)
            self.processor.set_center_freq(self.current_freq)
        except Exception:
            pass

        # update interferer relative frequencies and target tone relative freq
        for idx, abs_f in enumerate(self.interferer_freqs):
            rel = abs_f - self.current_freq
            try:
                self.interferers[idx].set_frequency(rel)
            except Exception:
                # some gnuradio versions use set_sampling_freq etc; ignore if not supported
                pass

        # update target tone to keep target_abs at correct rel position
        # choose which target is center (set target_abs to center)
        self.target_abs = self.current_freq
        try:
            self.target_tone.set_frequency(self.target_abs - self.current_freq)
        except Exception:
            pass

        print(f"[hop] center set to {int(self.current_freq)} Hz")

    def update_qtgui_center(self, center_hz):
        # The qtgui sink displays a frequency range; setting center helps visualization
        try:
            # update both sinks if present
            try:
                self.qt_pre.set_frequency_range(center_hz, int(self.samp_rate))
            except Exception:
                pass
            try:
                self.qt_post.set_frequency_range(center_hz, int(self.samp_rate))
            except Exception:
                pass
        except Exception:
            # some versions expose a slightly different API; ignore errors here
            pass

    def update_frequency(self):
        # Cycle the center frequency across the start..stop range
        if self.current_freq > self.stop_freq:
            self.current_freq = self.start_freq
        # update QT display center
        self.update_qtgui_center(self.current_freq)
        print(f"Processing frequency center: {int(self.current_freq)} Hz")
        self.current_freq += self.step_freq

    def closeEvent(self, event):
        self.stop()
        self.wait()
        event.accept()

    def _on_5ghz_changed(self, st):
        en = (st == QtCore.Qt.Checked)
        try:
            self.processor.set_include_5ghz(en)
        except Exception:
            pass

    def _on_trans_slider(self, v):
        self.trans_label.setText(str(v))
        try:
            self.processor.set_transition_width(float(v))
        except Exception:
            pass


def argument_parser():
    parser = ArgumentParser()
    parser.add_argument("--samp", type=float, default=1000000, help="Sample rate")
    parser.add_argument("--start", type=float, default=2410000000, help="Start frequency Hz")
    parser.add_argument("--stop", type=float, default=2475000000, help="Stop frequency Hz")
    parser.add_argument("--step", type=float, default=2000000, help="Step frequency Hz")
    parser.add_argument("--bw", type=float, default=20000000, help="Bandwidth shown in GUI")
    parser.add_argument("--hopms", type=int, default=1000, help="Hop timer in ms")
    return parser


def main():
    options = argument_parser().parse_args()

    if StrictVersion("4.5.0") <= StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
        style = gr.prefs().get_string('qtgui', 'style', 'raster')
        Qt.QApplication.setGraphicsSystem(style)

    qapp = Qt.QApplication(sys.argv)
    tb = SweepJammerSim(samp_rate=options.samp, start_freq=options.start, stop_freq=options.stop,
                        step_freq=options.step, bandwidth=options.bw, hop_ms=options.hopms)
    tb.start()
    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop(); tb.wait(); Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()


if __name__ == '__main__':
    main()
