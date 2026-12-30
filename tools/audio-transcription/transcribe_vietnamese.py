"""Transcribe Vietnamese speech with Zipformer. The app's background processor uses this for audio and video."""

from pathlib import Path
from types import SimpleNamespace

import av
import numpy as np

from transcribe_audio import SAMPLE_RATE, segment_records
from video_audio import decode_video_audio

MODEL_ID = "csukuangfj2/sherpa-onnx-zipformer-vi-30M-int8-2026-02-09"
MODEL_REVISION = "83e140db6d23fbb8480fd5fb868f74ab80e7092c"
# The model reads a whole piece at once, so long recordings are cut at the quietest moment in this range.
MIN_PIECE_SECONDS, MAX_PIECE_SECONDS = 20, 30
PAUSE_SECONDS = 1.0
LAST_TOKEN_SECONDS = 0.3  # The model only says when a token starts.


def decode_audio(path: Path) -> np.ndarray:
    resampler = av.AudioResampler(format="flt", layout="mono", rate=SAMPLE_RATE)
    chunks = []
    with av.open(str(path), metadata_errors="ignore") as container:
        for packet in container.demux(audio=0):
            try:
                frames = packet.decode()
            except av.error.InvalidDataError:
                continue  # One damaged packet should not lose the recording.
            chunks += [part.to_ndarray().reshape(-1) for frame in frames for part in resampler.resample(frame)]
    chunks += [part.to_ndarray().reshape(-1) for part in resampler.resample(None)]
    return np.concatenate(chunks) if chunks else np.zeros(0, np.float32)


def split_at_quiet(samples: np.ndarray) -> list[int]:
    """Sample positions where each piece starts, plus the end of the recording."""
    cuts, step = [0], SAMPLE_RATE // 10
    while len(samples) - cuts[-1] > MAX_PIECE_SECONDS * SAMPLE_RATE:
        first = cuts[-1] + MIN_PIECE_SECONDS * SAMPLE_RATE
        window = samples[first:cuts[-1] + MAX_PIECE_SECONDS * SAMPLE_RATE].reshape(-1, step)
        cuts.append(first + int(np.argmin((window ** 2).sum(axis=1))) * step + step // 2)
    return cuts + [len(samples)]


def first_sound(samples: np.ndarray) -> float:
    """Seconds of quiet before the sound starts."""
    step = SAMPLE_RATE // 50
    if len(samples) < step:
        return 0.0
    loudness = np.sqrt((samples[:len(samples) // step * step].reshape(-1, step) ** 2).mean(axis=1))
    quiet, loud = np.percentile(loudness, (10, 95))
    return int(np.argmax(loudness > quiet + 0.2 * (loud - quiet))) * step / SAMPLE_RATE


def timed_words(tokens, starts, offset: float, end: float) -> list:
    """Join word pieces into lowercase words. The model writes capitals, which hurt dense search."""
    words = []
    for token, start in zip(tokens, starts):
        start += offset
        # The model sometimes joins letters from two sentences into one word, across a long silence.
        if token.startswith((" ", "▁")) or not words or start - words[-1].end > PAUSE_SECONDS:
            words.append(SimpleNamespace(word=" " + token.strip(" ▁").lower(), start=start, end=start))
        else:
            words[-1].word += token.lower()
            words[-1].end = start
    for word, following in zip(words, [*(w.start for w in words[1:]), end]):
        word.end = min(word.end + LAST_TOKEN_SECONDS, following)
    return words


def transcribe_vietnamese(path: Path, source_id: str, cache_dir: Path, video: bool = False) -> dict:
    import sherpa_onnx
    from huggingface_hub import snapshot_download

    if video:
        samples, _, first_second = decode_video_audio(path, SAMPLE_RATE)
        samples = np.concatenate([np.zeros(round(first_second * SAMPLE_RATE), np.float32), samples])
    else:
        samples = decode_audio(path)
    model = Path(snapshot_download(MODEL_ID, revision=MODEL_REVISION, cache_dir=str(cache_dir), allow_patterns=["*.onnx", "tokens.txt"]))
    recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=str(model / "encoder.int8.onnx"), decoder=str(model / "decoder.onnx"),
        joiner=str(model / "joiner.int8.onnx"), tokens=str(model / "tokens.txt"), num_threads=2,
    )
    words = []
    cuts = split_at_quiet(samples)
    for start, end in zip(cuts, cuts[1:]):
        stream = recognizer.create_stream()
        stream.accept_waveform(SAMPLE_RATE, samples[start:end])
        recognizer.decode_stream(stream)
        # The model puts its first word at the start of a piece even when the piece starts with silence.
        sound = first_sound(samples[start:end])
        starts = [max(second, sound) for second in stream.result.timestamps]
        words += timed_words(stream.result.tokens, starts, start / SAMPLE_RATE, end / SAMPLE_RATE)

    groups = []
    for word in words:
        if not groups or word.start - groups[-1][-1].end > PAUSE_SECONDS:
            groups.append([])
        groups[-1].append(word)
    spoken = [SimpleNamespace(start=g[0].start, end=g[-1].end, text="".join(w.word for w in g), words=g) for g in groups]
    return {"segments": segment_records(spoken, source_id, len(samples) / SAMPLE_RATE)}
