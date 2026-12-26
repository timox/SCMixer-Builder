from array import array
import unittest

from bench import probes


class StereoProbeTests(unittest.TestCase):
    def test_compare_rejects_missing_or_different_signals(self):
        buffer = array("f", [0.]) * (48000*2*70)
        with self.assertRaises(ValueError):
            probes.compare(buffer)
        for block in range(1500):
            pos = (64*block + 63)*70
            values = [float(block % 50 == 0)] + [0.1]*34
            buffer[pos:pos+70] = array("f", values*2)
        self.assertEqual(probes.compare(buffer)["ticks"], 30)
        buffer[63*70+69] = 0.
        with self.assertRaisesRegex(ValueError, "bloc 0"):
            probes.compare(buffer)

    def test_pause_must_resume_and_preserve_levels(self):
        buffer = array("f", [0.]) * (48000*2*70)
        for block in range(1500):
            pos = (64*block + 63)*70
            values = [float(block % 50 == 0)] + [block+1.] * 34
            active = values.copy()
            if 450 <= block < 900:
                active[1:32] = [450.] * 31
            buffer[pos:pos+70] = array("f", values + active)
        buffer[64*70:65*70] = buffer[63*70:64*70]
        buffer[63*70+36] = 0.
        self.assertTrue(probes.compare(buffer, pause=True)["resumed"])
        buffer[(64*600+63)*70+69] = 0.
        with self.assertRaisesRegex(ValueError, "vumètres"):
            probes.compare(buffer, pause=True)

    def test_unknown_profile(self):
        with self.assertRaises(ValueError):
            probes.scenario("example", None, "unknown")
