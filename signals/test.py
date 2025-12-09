#!/usr/bin/env python3
"""
Simulated version of Barrage24 — no PlutoSDR required.

This runs a GUI that shows a simulated "emission" signal built from:
 - Gaussian noise (wideband)
 - a narrowband tone whose center frequency is inside the band
The tone amplitude is controlled by the attenuation slider (dB -> linear gain).
The display center frequency hops among a list every 5 seconds (same behavior as your original).
All hardware/iio references removed; safe to run on a normal PC with GNU Radio + PyQt5.
"""

import sys
import signal
import random
from argparse import ArgumentParser
from packaging.version import Version as StrictVersion
from PyQt5 import Qt, QtCore
from gnuradio import qtgui, analog, filter, blocks, gr
from gnuradio.filter import firdes
from gnuradio.fft import window
import sip

class SimBarrage24(gr.top_block, Qt.QWidget):
    def __init__(self, BW=15e6, samp_rate=2e6, uri=None, freq=2.42e9):
        gr.top_block.__init__(self, "SimBarrage24", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("SimBarrage24 (Simulated)")
        qtgui.util.check_set_qss()

        # Qt layout
        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)
        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll_layout.addWidget(self.top_scroll)
        self.top_scroll.setWidgetResizable(True)
        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)
        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        # Parameters
        self.BW = float(BW)
        self.samp_rate = float(samp_rate)
        self.uri = uri
        self.freq = float(freq)

        # Variables
        # attenuation in dB slider (acts on narrowband tone amplitude)
        self.attenuation = 10.0  # dB (slider range will set this)
        # tone amplitude linear multiplier (derived from attenuation)
        self._tone_gain = 10 ** (-self.attenuation / 20.0)

        # GUI attenuation control (dB)
        from gnuradio.qtgui import Range, RangeWidget
        self._attenuation_range = Range(-40, 10, 1, 10, 200)
        self._attenuation_win = RangeWidget(self._attenuation_range,
                                            self.set_attenuation,
                                            "attenuation (dB)",
                                            "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_layout.addWidget(self._attenuation_win)

        # QT GUI sink (spectrum + waterfall)
        self.qtgui_sink_x_0_0 = qtgui.sink_c(
            1024,                          # fftsize
            window.WIN_BLACKMAN_hARRIS,    # wintype
            self.freq,                     # fc (display center)
            self.BW,                       # bw (display bandwidth)
            "Emission (simulated)",        # name
            True, True, True, True, None
        )
        self.qtgui_sink_x_0_0.set_update_time(1.0/10)
        self._qtgui_sink_x_0_0_win = sip.wrapinstance(self.qtgui_sink_x_0_0.qwidget(), Qt.QWidget)
        self.qtgui_sink_x_0_0.enable_rf_freq(False)
        self.top_layout.addWidget(self._qtgui_sink_x_0_0_win)

        # Signal chain (simulation)
        # 1) wideband Gaussian noise (simulates broadband emission)
        self.noise_src = analog.noise_source_c(analog.GR_GAUSSIAN, 0.7, 0)

        # 2) narrowband tone (simulates a stronger carrier inside the band)
        # Start tone at center offset of 0 Hz (relative). We'll keep it inside the displayed BW.
        self.tone_freq_rel = 200e3  # relative tone offset from center (Hz)
        self.tone_src = analog.sig_source_c(self.samp_rate, analog.GR_COS_WAVE, self.tone_freq_rel, 1.0, 0)

        # 3) multiply_const block to control tone amplitude (attenuation slider drives this)
        self.tone_gain_block = blocks.multiply_const_cc(self._tone_gain)

        # 4) sum noise + tone
        self.adder = blocks.add_cc()

        # 5) optional low-pass to shape the emission (similar to original)
        # Use taps designed for current samp_rate and ~samp_rate/3 cutoff
        self.low_pass_filter_0 = filter.fir_filter_ccf(
            1,
            firdes.low_pass(1, self.samp_rate, (self.samp_rate / 3.0), (self.samp_rate / 12.0),
                            window.WIN_HAMMING, 6.76)
        )

        # 6) null sink to mimic the TX sink (discarded)
        self.sim_tx_sink = blocks.null_sink(gr.sizeof_gr_complex)

        # Connections
        self.connect(self.noise_src, (self.low_pass_filter_0, 0))
        self.connect(self.tone_src, (self.tone_gain_block, 0))
        self.connect((self.tone_gain_block, 0), (self.adder, 1))
        self.connect((self.low_pass_filter_0, 0), (self.adder, 0))
        # adder -> GUI sink and simulated TX sink
        self.connect((self.adder, 0), (self.qtgui_sink_x_0_0, 0))
        self.connect((self.adder, 0), (self.sim_tx_sink, 0))

        # Timer for center-frequency hopping (same idea as original)
        self.center_freqs = [2.41e9, 2.425e9, 2.44e9, 2.455e9, 2.47e9]
        self.bandwidth = self.BW
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_frequency)
        self.timer.start(5000)  # change every 5 seconds

        # small GUI update timer to ensure QT event loop responsiveness
        self.ui_timer = QtCore.QTimer()
        self.ui_timer.start(200)
        self.ui_timer.timeout.connect(lambda: None)

    # Attenuation slider callback (dB -> linear)
    def set_attenuation(self, attenuation):
        self.attenuation = float(attenuation)
        linear = 10 ** (-self.attenuation / 20.0)  # convert dB attenuation to linear gain
        self.tone_gain_block.set_k(linear)

    def update_frequency(self):
        freq = random.choice(self.center_freqs)
        self.freq = float(freq)
        lower_freq = self.freq - self.bandwidth / 2.0
        upper_freq = self.freq + self.bandwidth / 2.0
        # update display center (no hardware)
        self.qtgui_sink_x_0_0.set_frequency_range(self.freq, self.bandwidth)
        print(f"Display center frequency set to: {int(self.freq)} Hz")
        print(f"Display range: {int(lower_freq)} - {int(upper_freq)} Hz")

    def closeEvent(self, event):
        self.stop()
        self.wait()
        event.accept()

def argument_parser():
    parser = ArgumentParser()
    parser.add_argument("--freq", dest="freq", type=float, default=2.42e9,
                        help="Initial display center frequency (Hz)")
    parser.add_argument("--samp", dest="samp", type=float, default=2e6,
                        help="Sample rate (Hz)")
    parser.add_argument("--bw", dest="bw", type=float, default=15e6,
                        help="Display bandwidth (Hz)")
    return parser

def main():
    args = argument_parser().parse_args()
    if StrictVersion("4.5.0") <= StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
        style = gr.prefs().get_string('qtgui', 'style', 'raster')
        Qt.QApplication.setGraphicsSystem(style)
    qapp = Qt.QApplication(sys.argv)

    tb = SimBarrage24(BW=args.bw, samp_rate=args.samp, freq=args.freq)
    tb.start()
    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()
        qapp.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    qapp.exec_()

if __name__ == "__main__":
    main()
