"""Fit a small spectral dictionary and syllable transition model to the supplied short."""
import argparse
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

RATE = 24000
FRAME = 960
HOP = 120
EPS = 1e-9
# Boundaries for this clip, checked against speaker captions and the pitch change.
CUTS = {
    "yier": [.025, .26, .47, .676, .90, 1.175, 1.47, 1.762, 2.076, 2.35, 2.566,
             2.817, 3.214, 3.49, 3.64, 3.866, 4.12, 4.46, 4.805],
    "bubu": [4.946, 5.35, 5.785, 6.115, 6.445, 6.758, 7.095, 7.485, 7.91, 8.22],
}


def fit(matrix, count, rng, steps=60):
    basis = matrix[:, rng.choice(matrix.shape[1], count)].copy() + EPS
    weights = rng.random((count, matrix.shape[1]))
    for _ in range(steps):
        weights *= (basis.T @ matrix) / ((basis.T @ basis) @ weights + EPS)
        basis *= (matrix @ weights.T) / (basis @ (weights @ weights.T) + EPS)
        basis /= np.linalg.norm(basis, axis=0) + EPS
    return basis


def isolate(audio, rng):
    window = np.hanning(FRAME)
    frames = np.lib.stride_tricks.sliding_window_view(audio, FRAME)[::HOP]
    spectrum = np.fft.rfft(frames * window).T
    power = np.abs(spectrum)
    times = (np.arange(len(frames)) * HOP + FRAME / 2) / RATE
    quiet = (times > 11.1) | ((times > 8.32) & (times < 8.76))
    quiet |= np.mean(frames ** 2, axis=1) < .003
    music = fit(power[:, quiet], 20, rng)
    cleaned = {}
    for actor, cuts in CUTS.items():
        mask = (times >= cuts[0]) & (times <= cuts[-1])
        if actor == "yier":
            mask |= (times > 8.9) & (times < 10.65)
        voice = fit(power[:, mask & ~quiet], 36, rng)
        basis = np.column_stack((voice, music))
        weights = np.ones((basis.shape[1], len(frames)))
        target, gram = basis.T @ power, basis.T @ basis
        for _ in range(50):
            weights *= target / (gram @ weights + EPS)
        speech = voice @ weights[:voice.shape[1]]
        backing = music @ weights[voice.shape[1]:]
        gain = speech ** 2 / (speech ** 2 + 2 * backing ** 2 + EPS)
        gain *= np.clip((np.fft.rfftfreq(FRAME, 1/RATE)[:, None] - 200) / 100, 0, 1)
        result = np.zeros_like(audio)
        for i, frame in enumerate(np.fft.irfft((gain * spectrum).T)):
            result[i*HOP:i*HOP+FRAME] += frame * window
        cleaned[actor] = result / (window @ window / HOP)
    return cleaned


def segment(audio, start, end):
    chunk = audio[round(start*RATE):round(end*RATE)].copy()
    fade = np.linspace(0, 1, 240)
    chunk[:240] *= fade
    chunk[-240:] *= fade[::-1]
    return chunk


def phrases(actor, audio, rng):
    cuts = CUTS[actor]
    units = [segment(audio, a, b) for a, b in zip(cuts, cuts[1:])]
    # Similar syllables can lead into one another's recorded successors.
    features = []
    for unit in units:
        frames = np.lib.stride_tricks.sliding_window_view(unit, FRAME)[::HOP]
        energy = np.abs(np.fft.rfft(frames * np.hanning(FRAME))).mean(axis=0)
        features.append(energy / (np.linalg.norm(energy) + EPS))
    similarity = np.array(features) @ np.array(features).T
    transition = np.zeros_like(similarity)
    transition[:, 1:] = np.exp(7 * similarity[:, :-1])
    np.fill_diagonal(transition, 0)
    # Keep three full calls with the original inflection, then sample new turns.
    splits = (0, 7, 12, 18) if actor == "yier" else (0, 3, 6, 9)
    for a, b in zip(splits, splits[1:]):
        yield segment(audio, cuts[a], cuts[b])
    for start, length in [(0, 3), (2, 4), (1, 5), (4, 3), (0, 5)]:
        sequence = [start]
        while len(sequence) < length:
            probs = transition[sequence[-1]].copy()
            probs[sequence] = 0
            sequence.append(rng.choice(len(units), p=probs/probs.sum()))
        yield np.concatenate([units[i] for i in sequence])


def write(path, samples):
    rms = np.sqrt(np.mean(samples**2))
    if rms < .005:
        raise ValueError(f"Missing voice in {path.name}")
    samples = samples * min(.15/rms, .94/np.max(np.abs(samples)))
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, RATE, 0, "NONE", ""))
        output.writeframes((samples * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    args = parser.parse_args()
    raw = subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error",
        "-i", str(args.clip), "-vn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"])
    audio = np.frombuffer(raw, dtype="<f4").astype(float)
    if not 13.2 < len(audio)/RATE < 13.5:
        parser.error("Expected the 13.3-second 阿哒哒 clip")
    folder = Path(__file__).resolve().parent / "sounds"
    rng = np.random.default_rng(42)
    voices = isolate(audio, rng)
    for actor, signal in voices.items():
        for index, phrase in enumerate(phrases(actor, signal, rng)):
            write(folder / f"{actor}-bear-{index}.wav", phrase)
    write(folder / "yier-bear-cry.wav", segment(voices["yier"], 8.885, 10.78))
