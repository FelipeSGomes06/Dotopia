"""Rebuild Dot Ore sound effects from synthesis. Requires numpy, scipy and imageio-ffmpeg."""
from pathlib import Path
import subprocess

import imageio_ffmpeg
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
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


def ring(track, start, freq, amplitude, decay, attack=.001, bend=0):
    t = np.arange(len(track) - round(start * SR)) / SR
    phase = 2 * np.pi * freq * (t + bend * .012 * (1 - np.exp(-t / .012)))
    env = (1 - np.exp(-t / attack)) * np.exp(-t / decay)
    mix(track, env * np.sin(phase), start, amplitude)


def grain(track, start, low, high, amplitude, decay):
    t = np.arange(round(8 * decay * SR)) / SR
    filt = signal.butter(2, (low, high), fs=SR, btype='bandpass', output='sos')
    noise = signal.sosfilt(filt, RNG.standard_normal(len(t)))
    mix(track, noise / noise.std() * np.exp(-t / decay), start, amplitude)


def glass(track, start, freq, amplitude, decay):
    # Slightly detuned pairs beat slowly like two coupled crystal facets.
    for ratio, gain, tail in [(1, .70, 1), (1.0038, .30, .85), (2.012, .28, .56),
                              (2.714, .11, .27), (4.09, .08, .21), (5.43, .032, .16)]:
        ring(track, start, freq * ratio, amplitude * gain, decay * tail, .0018, .007)


def impact(index, breaking):
    y = blank(.64 if breaking else .28)
    f = (1320, 1481, 1661, 1975)[index]
    grain(y, 0, 1700, 9800, .26, .006)
    grain(y, .002, 250, 1360, .29, .019)
    grain(y, .004, 95, 340, .22, .024)
    grain(y, .009, 3000, 7400, .075, .022)
    ring(y, .001, 145 + 7 * index, .54, .018, bend=.76)
    glass(y, .002, f, .14 if breaking else .19, .064)
    ring(y, .002, 2.43 * f, .10, .022)
    for _ in range(4):
        at = RNG.uniform(.002, .038)
        grain(y, at, 630, 5400, .14, .003)
        ring(y, at, RNG.uniform(2300, 5000), .08, .011)
    if breaking:
        ring(y, .006, 95, .49, .032, bend=.6)
        grain(y, .011, 160, 1600, .18, .028)
        for _ in range(25):
            at = .006 + RNG.exponential(.065)
            grain(y, at, 1300, 7800, .15 * np.exp(-at * 7), .005)
            glass(y, at, RNG.uniform(1880, 4200), .14 * np.exp(-at * 7), .044)
        for i in range(8):
            at = .085 + .027 * i + RNG.uniform(0, .024)
            ring(y, at, RNG.uniform(2650, 6300), .07 * .83 ** i, .035)
    return np.tanh(y * .95)


def flourish(index):
    y = blank(1.55)
    # The note spacing leaves room for the stone fracture.
    timing = (.068, .169, .294) if index == 0 else (.075, .152, .252)
    for at, f, a, decay in zip(timing, (659.26, 987.77, 1318.51), (.62, .49, .39), (.224, .209, .24)):
        glass(y, at, f, a, decay)
        ring(y, at, f / 2, a * .4, .15, .009, .075)
        grain(y, at, 2500, 6700, .022, .016)
    for i in range(7):
        at = .22 + i * .048 + RNG.uniform(0, .02)
        f = RNG.choice([1661, 1975, 2637, 2960]) * RNG.uniform(.995, 1.005)
        ring(y, at, f, .13 * (.88 ** i), .093, .005)
    # Short diffuse reflections, summed in mono for in-world positioning.
    t = np.arange(round(.63 * SR)) / SR
    ir = RNG.normal(size=t.shape) * np.exp(-t / .125)
    ir = signal.sosfilt(signal.butter(2, 4500, fs=SR, output='sos'), ir)
    mix(y, signal.fftconvolve(y, ir / np.linalg.norm(ir)), .027, .49)
    return y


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
    hits = [render(f'hit{i+1}', impact(i, False), .46) for i in range(4)]
    breaks = [render(f'break{i+1}', impact(i, True), .45) for i in range(3)]
    chimes = [render(f'harvest{i+1}', flourish(i), .18) for i in range(2)]
    # sounds.json compensates for Minecraft's 0.5x hit and 0.8x break pitch.
    preview = blank(4.65)
    for cycle, order in enumerate([(3, 3, 1, 2), (2, 3, 0, 1)]):
        start = .05 + 2.15 * cycle
        for i, variant in enumerate(order):
            mix(preview, hits[variant], start + i * .2, .25)
        mix(preview, breaks[2 - cycle], start + .75)
        mix(preview, chimes[cycle], start + .75, .8)
    preview = signal.resample_poly(preview, 1, 2)
    wavfile.write(ROOT / 'docs/Dot-Ore.wav', 24000, (preview * (28000 / abs(preview).max())).astype('<i2'))


if __name__ == '__main__':
    main()
