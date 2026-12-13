"""Rebuild Dot Ore sound effects from synthesis. Requires numpy, scipy and imageio-ffmpeg."""
from pathlib import Path
import subprocess

import imageio_ffmpeg
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'src/main/resources/assets/dotopia/sounds/block/dot_ore'
SR = 48000
RNG = np.random.default_rng(1211)
FF = imageio_ffmpeg.get_ffmpeg_exe()


def blank(duration):
    return np.zeros(round(duration * SR))


def mix(track, source, start, gain=1):
    i = round(start * SR)
    part = source[:len(track) - i]
    track[i:i + len(part)] += gain * part


def grain(track, start, low, high, amplitude, decay, attack=.0008):
    t = np.arange(round(8 * decay * SR)) / SR
    filt = signal.butter(2, (low, high), fs=SR, btype='bandpass', output='sos')
    noise = signal.sosfilt(filt, RNG.standard_normal(len(t)))
    envelope = (1 - np.exp(-t / attack)) * np.exp(-t / decay)
    mix(track, noise / noise.std() * envelope, start, amplitude)


def facet(track, start, freq, amplitude, decay, attack):
    # Several nearby modes of a small piece of glass, excited together.
    for ratio, weight, life in [(1, .61, 1), (1.004, .39, .76), (.990, .21, .44),
                                (1.51, .09, .52), (2.38, .13, .34), (3.21, .055, .25)]:
        onset = start + RNG.uniform(0, .0025)
        t = np.arange(round(7 * life * decay * SR)) / SR
        f = freq * ratio * RNG.uniform(.997, 1.003)
        wave = np.sin(2 * np.pi * f * t + RNG.uniform(0, 2 * np.pi))
        env = (1 - np.exp(-t / attack)) * np.exp(-t / (decay * life))
        mix(track, wave * env, onset, amplitude * weight)


def reflect(y, amount, decay):
    # A short diffuse tail ties the little impacts together.
    t = np.arange(round(6 * decay * SR)) / SR
    ir = RNG.standard_normal(len(t)) * np.exp(-t / decay)
    ir = signal.sosfilt(signal.butter(2, 3400, fs=SR, output='sos'), ir)
    mix(y, signal.fftconvolve(y, ir / np.linalg.norm(ir)), .015, amount)
    return signal.sosfilt(signal.butter(2, (75, 6950), fs=SR, btype='bandpass', output='sos'), y)


def impact(index, breaking):
    y = blank(.78 if breaking else .37)
    # A rough stone contact with a few independent chips, without a pitch sweep.
    grain(y, 0, 1420, 7000, .24, .006)
    grain(y, .001, 340, 1820, .19, .014)
    grain(y, .002, 102, 325, .20, .018, .0018)
    grain(y, .007, 1260, 5500, .089, .026)
    grain(y, .016, 420, 1450, .049, .037, .006)
    facet(y, .003, (1360, 1520, 1420, 1620)[index], .17, .067, .0019)
    for _ in range(8):
        at = RNG.uniform(.002, .081)
        f = RNG.uniform(860, 3350)
        grain(y, at, f * .65, f * 1.45, .13 * np.exp(-at * 17), .005)
    if breaking:
        grain(y, .012, 125, 800, .147, .030, .003)
        grain(y, .027, 520, 4200, .054, .069, .008)
        for _ in range(30):
            at = .006 + RNG.exponential(.07)
            f = RNG.uniform(1400, 4320)
            grain(y, at, f * .38, f * 1.58, .136 * np.exp(-at * 8), .007)
            facet(y, at, f, .095 * np.exp(-at * 7), .038, .0015)
        for _ in range(9):
            at = RNG.uniform(.085, .32)
            grain(y, at, 890, 4300, .045 * np.exp(-at * 5), .007)
            facet(y, at, RNG.uniform(2350, 3950), .072 * np.exp(-at * 5), .062, .002)
    return reflect(y, .23, .063)


def flourish(index):
    y = blank(1.55)
    # The three pitches emerge from the same fracture, with overlapping attacks.
    timing = (.049, .124, .216) if index == 0 else (.043, .105, .243)
    for at, f, a, decay in zip(timing, (659, 988, 1319), (.32, .27, .18), (.16, .213, .225)):
        facet(y, at, f * RNG.uniform(.994, 1.006), a, decay, .018)
        grain(y, at, f * .83, f * 1.21, a * .21, .079, .014)
    for _ in range(14):
        at = RNG.uniform(.042, .43)
        f = RNG.choice([1661, 1975, 2637, 2960]) * RNG.uniform(.986, 1.014)
        facet(y, at, f, .075 * np.exp(-at * 4), RNG.uniform(.042, .10), .008)
    return reflect(y, .36, .132)


def render(name, y, peak):
    y[-960:] *= np.linspace(1, 0, 960)
    y = y * (peak / abs(y).max())
    path = OUT / (name + '.ogg')
    cmd = [FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-',
           '-c:a', 'libvorbis', '-q:a', '6', '-fflags', '+bitexact', str(path)]
    subprocess.run(cmd, input=y.astype('<f4').tobytes(), check=True)
    decoded = subprocess.check_output([FF, '-v', 'error', '-i', str(path), '-f', 'f32le', '-'])
    result = np.frombuffer(decoded, '<f4')
    assert np.isfinite(result).all() and .05 < abs(result).max() < .99
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hits = [render(f'hit{i+1}', impact(i, False), .395) for i in range(4)]
    breaks = [render(f'break{i+1}', impact(i, True), .365) for i in range(3)]
    chimes = [render(f'harvest{i+1}', flourish(i), .087) for i in range(2)]
    # sounds.json compensates for Minecraft's 0.5x hit and 0.8x break pitch.
    preview = blank(4.65)
    for cycle, order in enumerate([(3, 3, 1, 2), (2, 3, 0, 1)]):
        start = .05 + 2.15 * cycle
        for i, variant in enumerate(order):
            mix(preview, hits[variant], start + i * .2, .25)
        mix(preview, breaks[2 - cycle], start + .75)
        mix(preview, chimes[cycle], start + .75, .8)
    preview = signal.resample_poly(preview, 1, 2)
    wavfile.write(ROOT / 'docs/dotium/media/Dot-Ore.wav', 24000, (preview * (28000 / abs(preview).max())).astype('<i2'))


if __name__ == '__main__':
    main()
