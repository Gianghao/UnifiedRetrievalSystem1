"""Check cutting, word times and the video timeline with a stand-in for the speech model."""

from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
import wave

import numpy as np

from test_transcribe_video import make_video
from transcribe_audio import SAMPLE_RATE
from transcribe_vietnamese import decode_audio, first_sound, split_at_quiet, timed_words, transcribe_vietnamese


class FakeRecognizer:
    """Hears `XIN CHÀO` where the sound starts, but like the real model puts the first word at the start of the piece."""

    def create_stream(self):
        stream = SimpleNamespace()
        stream.accept_waveform = lambda rate, samples: setattr(stream, "samples", samples)
        return stream

    def decode_stream(self, stream):
        loud = np.flatnonzero(np.abs(stream.samples) > 0.1)
        at = [0.0, loud[0] / SAMPLE_RATE + 0.2, loud[0] / SAMPLE_RATE + 0.3] if loud.size else []
        stream.result = SimpleNamespace(tokens=[" XIN", " CH", "ÀO"][:len(at)], timestamps=at)


class VietnameseTranscriptionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def transcribe(self, path, **options):
        sherpa, hub = MagicMock(), MagicMock()
        sherpa.OfflineRecognizer.from_transducer.return_value = FakeRecognizer()
        hub.snapshot_download.return_value = str(self.folder)
        with patch.dict(sys.modules, sherpa_onnx=sherpa, huggingface_hub=hub):
            return [(s["start_seconds"], s["end_seconds"], s["text"]) for s in
                    transcribe_vietnamese(path, "source", self.folder, **options)["segments"]]

    def write_wav(self, samples):
        path = self.folder / "sample.wav"
        with wave.open(str(path), "wb") as target:
            target.setnchannels(1), target.setsampwidth(2), target.setframerate(SAMPLE_RATE)
            target.writeframes((samples * 32767).astype(np.int16).tobytes())
        return path

    def test_words_are_lowercase_and_never_overlap(self):
        words = timed_words([" CHÌA", " KH", "ÓA", " Ở"], [1.0, 1.1, 1.2, 4.0], offset=20.0, end=24.1)
        self.assertEqual([w.word for w in words], [" chìa", " khóa", " ở"])
        self.assertEqual([(round(w.start, 2), round(w.end, 2)) for w in words], [(21.0, 21.1), (21.1, 21.5), (24.0, 24.1)])

    def test_a_word_never_spans_a_long_silence(self):
        words = timed_words([" LÁ", " É", "O"], [28.0, 28.7, 43.8], offset=0.0, end=60.0)
        self.assertEqual([(w.word, w.start) for w in words], [(" lá", 28.0), (" é", 28.7), (" o", 43.8)])

    def test_long_recordings_are_cut_at_the_quietest_moment(self):
        samples = np.full(70 * SAMPLE_RATE, 0.5, np.float32)
        samples[25 * SAMPLE_RATE:26 * SAMPLE_RATE] = 0
        cuts = [c / SAMPLE_RATE for c in split_at_quiet(samples)]
        self.assertTrue(25 <= cuts[1] <= 26)
        self.assertEqual((cuts[0], cuts[-1]), (0, 70))
        self.assertTrue(all(b - a <= 30 for a, b in zip(cuts, cuts[1:])))
        self.assertEqual(split_at_quiet(samples[:SAMPLE_RATE]), [0, SAMPLE_RATE])

    def test_times_count_from_the_start_of_a_long_recording(self):
        samples = np.zeros(50 * SAMPLE_RATE, np.float32)
        samples[12 * SAMPLE_RATE:13 * SAMPLE_RATE] = samples[45 * SAMPLE_RATE:46 * SAMPLE_RATE] = 0.5
        path = self.write_wav(samples)
        self.assertEqual(len(decode_audio(path)), len(samples))
        (first, _, text), (second, _, _) = self.transcribe(path)
        self.assertEqual(text, "xin chào")
        self.assertAlmostEqual(first, 12, delta=0.05)
        self.assertAlmostEqual(second, 45, delta=0.05)

    def test_quiet_background_noise_is_not_the_start_of_speech(self):
        samples = np.random.default_rng(1).normal(0, 0.02, 10 * SAMPLE_RATE).astype(np.float32)
        samples[4 * SAMPLE_RATE:8 * SAMPLE_RATE] += 0.3
        self.assertEqual(first_sound(samples), 4.0)
        self.assertEqual(first_sound(np.zeros(5, np.float32)), 0.0)

    def test_silent_recording_has_no_segments(self):
        self.assertEqual(self.transcribe(self.write_wav(np.zeros(SAMPLE_RATE, np.float32))), [])

    def test_video_times_include_the_delay_before_its_sound(self):
        path = self.folder / "sample.mkv"
        make_video(path, with_audio=True)   # sound starts 1 s after the picture
        self.assertEqual(self.transcribe(path, video=True)[0][0], 1.0)


if __name__ == "__main__":
    unittest.main()
