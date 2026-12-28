"""Makes every sound effect and the placeholder music from numbers alone.
No recordings are used. Needs numpy, which Blender includes:

  blender --background --python tools/generate_sounds.py
"""
import json, os, wave
import numpy as np

RATE = 22050
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audio", "effects")
rng = np.random.default_rng(7)


def time(seconds):
    return np.arange(int(RATE * seconds)) / RATE


def band(seconds, low, high):
    """Noise containing only the frequencies between low and high (Hz). Because
    it is made from whole waves, its end joins its start, so it loops cleanly."""
    n = int(RATE * seconds)
    f = np.fft.rfftfreq(n, 1 / RATE)
    shape = 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
    x = np.fft.irfft(shape * np.exp(2j * np.pi * rng.random(len(f))), n)
    return x / np.abs(x).max()


def add(track, sound, at, loud=1.0):
    """Mixes a sound in. What runs past the end wraps round to the start."""
    where = (int(at * RATE) + np.arange(len(sound))) % len(track)
    np.add.at(track, where, sound * loud)


def pluck(pitch, seconds, soft=0.5):
    """A plucked or struck string (the Karplus-Strong method): a burst of noise
    goes round a loop and loses its brightness on every turn."""
    n = int(RATE / pitch)
    loop = rng.uniform(-1, 1, n)
    for _ in range(2):
        loop = soft * loop + (1 - soft) * np.roll(loop, 1)
    out = []
    for _ in range(int(RATE * seconds / n) + 1):
        out.append(loop)
        loop = 0.996 * 0.5 * (loop + np.roll(loop, 1))
    out = np.concatenate(out)[:int(RATE * seconds)]
    return out * np.minimum(1, (len(out) - np.arange(len(out))) / (0.1 * RATE))


def footstep():
    t = time(0.16)
    heel = np.sin(2 * np.pi * rng.uniform(75, 100) * t) * np.exp(-t * 60)
    scuff = band(0.16, 700, 3200) * np.exp(-t * 45)
    toe = np.roll(band(0.16, 900, 2600) * np.exp(-t * 60), int(0.05 * RATE))
    toe[:int(0.05 * RATE)] = 0
    return heel + 0.5 * scuff + 0.25 * toe


def chime(notes, gap):
    out = np.zeros(int(RATE * (gap * len(notes) + 0.9)))
    for i, note in enumerate(notes):
        t = time(0.85)
        add(out, (np.sin(2 * np.pi * note * t) + 0.3 * np.sin(4 * np.pi * note * t)) * np.exp(-t * 6) * np.minimum(1, t * 200), i * gap)
    return out


def stamp():
    t = time(0.35)
    return np.sin(2 * np.pi * 70 * t) * np.exp(-t * 22) + 0.6 * band(0.35, 200, 1500) * np.exp(-t * 40)


def music():
    """PLACEHOLDER, until real recordings are commissioned or licensed. A random
    walk over a scale, with hand-drum sounds; it is not a real melody."""
    beat, bars = 0.30, 14
    out = np.zeros(int(RATE * beat * 6 * bars))
    scale = [293.7 * 2 ** (c / 1200) for c in (0, 150, 300, 500, 700, 800, 1000, 1200, 1350, 1500)]
    step = 4
    for i in range(6 * bars):
        at = i * beat
        if i % 6 in (0, 3) or rng.random() < 0.62:
            step = int(np.clip(step + rng.integers(-2, 3), 0, 9)) if i < 6 * (bars - 1) else max(step - 1, 0)
            for k in range(3 if rng.random() < 0.2 else 1):      # A short roll now and then
                add(out, pluck(scale[step], 1.6, 0.35), at + k * beat / 3, 0.5)
        if i % 6 == 0:
            add(out, pluck(146.8, 2.2, 0.6), at, 0.55)
        if i % 6 in (0, 2, 3, 5):
            t = time(0.25)
            low = i % 6 in (0, 3)
            drum = np.sin(2 * np.pi * (95 if low else 210) * t) * np.exp(-t * (18 if low else 40)) + 0.25 * band(0.25, 400, 2500) * np.exp(-t * 70)
            add(out, drum, at, 0.35 if low else 0.2)
    return out


def save(name, sound, peak, loop=False):
    sound = sound / np.abs(sound).max() * peak
    path = os.path.join(FOLDER, name + ".wav")
    with wave.open(path, "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(RATE)
        f.writeframes((sound * 32767).astype("<i2").tobytes())
    # Tell Godot which sounds repeat for ever, and to store them compressed.
    settings = {"force/8_bit": "false", "force/mono": "false", "force/max_rate": "false", "edit/trim": "false", "edit/normalize": "false",
                "edit/loop_mode": "2" if loop else "1", "edit/loop_begin": "0", "edit/loop_end": "-1", "compress/mode": "2"}
    with open(path + ".import", "w") as f:
        f.write('[remap]\n\nimporter="wav"\ntype="AudioStreamWAV"\n\n[deps]\n\nsource_file="res://audio/effects/%s.wav"\n\n[params]\n\n' % name)
        f.write("\n".join("%s=%s" % item for item in settings.items()) + "\n")
    print("sound: %-20s %5.1f s  loudness %.3f  join %.3f" % (name, len(sound) / RATE, np.sqrt(np.mean(sound ** 2)), abs(sound[0] - sound[-1])))


os.makedirs(FOLDER, exist_ok=True)
for i in range(4):
    save("footstep_%d" % (i + 1), footstep(), 0.6)
save("goal", chime([659, 880], 0.12), 0.45)
save("sorry", chime([392, 330], 0.14), 0.35)
save("stamp", stamp(), 0.8)
save("music_placeholder", music(), 0.7, True)
