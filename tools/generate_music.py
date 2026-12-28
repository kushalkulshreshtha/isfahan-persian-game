"""Plays the original music for the concert, from numbers alone:

  blender --background --python tools/generate_music.py

Both pieces were written for this game and borrow no existing melody. The love
song has the lines of data/scenarios/song.json recited over it, so make those
voice clips first (tools/generate_audio.py). Reading them needs macOS. The music leans on the mood of the Persian mode Esfahan (a minor scale with a
raised seventh, resting on D). To use a real recording instead, put the file in
audio/music/ and change its name in audio/music/manifest.json.
"""
import json, os, subprocess, tempfile, wave
import numpy as np

RATE = 22050
BEAT = 60 / 72                   # 72 beats a minute, four beats in a bar
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
rng = np.random.default_rng(3)
STEPS = {"C": 0, "C#": 1, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "Bb": 10}

# The tune: "note beats", one bar to a line.
OPENING = """
A4 1.5  Bb4 .5  A4 1  F4 1
G4 1.5  F4 .5  E4 2
F4 1  G4 .5  A4 .5  D5 1.5  C#5 .5
A4 4
Bb4 1.5  A4 .5  G4 1  Bb4 1
A4 1.5  G4 .5  F4 2
E4 1  F4 .5  G4 .5  C#4 1  E4 1
D4 4
"""
MIDDLE = """
D5 1  F5 1.5  E5 .5  D5 1
C#5 .5  D5 .5  Bb4 3
G4 .5  A4 .5  Bb4 1  D5 1.5  Bb4 .5
A4 4
F4 1  A4 1.5  G4 .5  F4 1
G4 .5  F4 .5  E4 1  G4 2
C#5 1  Bb4 .5  A4 .5  G4 1  E4 1
A4 4
"""
CHORUS = """
Bb4 1  D5 1.5  C5 .5  Bb4 1
C5 1  Bb4 .5  A4 .5  G4 2
A4 1  C5 1.5  Bb4 .5  A4 1
A4 .5  G4 .5  F4 3
G4 1  Bb4 1  A4 .5  G4 .5  F4 1
E4 1.5  F4 .5  G4 1  C#5 1
D5 1.5  A4 .5  Bb4 1  A4 1
F4 .5  E4 .5  D4 3
"""
CHORUS_CHORDS = "Gm C F Dm Gm A Dm Dm".split()
OPENING_CHORDS = "Dm A Dm Dm Gm Dm A Dm".split()
MIDDLE_CHORDS = "Dm Gm Gm Dm Dm C A A".split()
CHORDS = {"Dm": ["D3", "A3", "D4", "F4"], "Gm": ["G2", "D3", "Bb3", "D4"], "A": ["A2", "E3", "A3", "C#4"], "C": ["C3", "G3", "C4", "E4"], "F": ["F2", "C3", "A3", "C4"]}


def pitch(name):
    return 440 * 2 ** ((STEPS[name[:-1]] - 9) / 12 + int(name[-1]) - 4)


def add(track, sound, at, loud):
    """Mixes a sound in. What runs past the end wraps round, so it loops."""
    where = (int(at * RATE) + np.arange(len(sound))) % len(track)
    np.add.at(track, where, sound * loud)


def string(f, seconds, ring, bright, courses=(0,)):
    """A string: high overtones start softer and fade sooner. A santur has
    several strings to a note, each tuned a hair apart (courses, in cents)."""
    t = np.arange(int(RATE * seconds)) / RATE
    out = np.zeros(len(t))
    for cents in courses:
        g = f * 2 ** (cents / 1200)
        for k in range(1, 13):
            if g * k < RATE * 0.45:
                out += np.sin(2 * np.pi * g * k * t + rng.uniform(0, 6)) * bright ** (k - 1) * np.exp(-t * (1 + 0.45 * k) / ring)
    fade = np.minimum(1, t * 500) * np.minimum(1, (seconds - t) / 0.08)
    return out * fade / len(courses)


def santur(track, name, at, beats, loud):
    """Long notes are rolled, as santur players do, swelling and dying away."""
    add(track, string(pitch(name), 2.4, 0.9, 0.62, (-3, 0, 4)), at, loud)
    if beats >= 2:
        hits = int(beats * BEAT * 9)
        for i in range(2, hits - 2):
            swell = 0.16 + 0.26 * np.sin(np.pi * i / hits)
            add(track, string(pitch(name), 0.7, 0.35, 0.55, (-3, 4)), at + i * beats * BEAT / hits + rng.uniform(-.006, .006), loud * swell)


def daf(low):
    t = np.arange(int(RATE * 0.5)) / RATE
    noise = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(5) / 5, "same")
    return np.sin(2 * np.pi * (82 if low else 170) * t) * np.exp(-t * (11 if low else 26)) + 0.22 * noise * np.exp(-t * (28 if low else 45))


def tune(track, text, first_bar, octave_echo=False):
    at = first_bar * 4 * BEAT
    for bar in text.strip().splitlines():
        words = bar.split()
        assert sum(map(float, words[1::2])) == 4, bar
        for name, beats in zip(words[::2], map(float, words[1::2])):
            santur(track, name, at + rng.uniform(0, 0.012), beats, 0.5)
            if octave_echo and beats >= 1:
                add(track, string(pitch(name) / 2, 1.8, 0.7, 0.5), at + 0.02, 0.22)
            at += beats * BEAT


def accompany(track, chords, drum_bars):
    """The tar's rolling pattern under everything, and the drum in some bars."""
    for bar, chord in enumerate(chords):
        start = bar * 4 * BEAT
        for eighth, voice in enumerate((0, 1, 2, 3, 2, 1, 3, 2)):
            add(track, string(pitch(CHORDS[chord][voice]), 1.9, 0.6, 0.5), start + eighth * BEAT / 2 + rng.uniform(0, 0.01), 0.30 if eighth % 4 == 0 else 0.19)
        if bar in drum_bars:
            for beat, low in ((0, True), (1.5, False), (2, True), (3, False), (3.5, False)):
                add(track, daf(low), start + beat * BEAT, 0.26 if low else 0.10)


def echo(track):
    """A courtyard's echo."""
    return track + sum(loud * np.roll(track, int(delay * RATE)) for delay, loud in
                       ((0.043, .22), (0.071, .18), (0.113, .15), (0.167, .11), (0.241, .08), (0.347, .05)))


def save(name, track, peak):
    track = np.tanh(track / np.abs(track).max() * 1.6)
    track *= peak / np.abs(track).max()
    with wave.open(os.path.join(ROOT, "audio", "music", name + ".wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(RATE)
        f.writeframes((track * 32767).astype("<i2").tobytes())
    print("music: %-26s %.1f s  loudness %.3f  join %.3f" % (name, len(track) / RATE, np.sqrt(np.mean(track ** 2)), abs(track[0] - track[-1])))


def spoken(audio_id):
    """A voice clip as numbers, without the silence around it."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "clip.wav")
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@%d" % RATE, os.path.join(ROOT, "audio", "phrases", audio_id + ".mp3"), path], check=True)
        with wave.open(path) as f:
            sound = np.frombuffer(f.readframes(f.getnframes()), "<i2") / 32768
    loud = np.flatnonzero(np.abs(sound) > 0.012)
    sound = sound[max(loud[0] - 400, 0):loud[-1] + 1500]
    return sound / np.sqrt(np.mean(sound ** 2)) * 0.13


def evening():
    """Two bars alone, tune, middle, tune again with a lower string, two to close."""
    chords = ["Dm", "Dm"] + OPENING_CHORDS + MIDDLE_CHORDS + OPENING_CHORDS + ["Gm", "Dm"]
    track = np.zeros(int(RATE * BEAT * 4 * len(chords)))
    accompany(track, chords, range(10, len(chords) - 2))
    tune(track, OPENING, 2)
    tune(track, MIDDLE, 10)
    tune(track, OPENING, 18, True)
    save("evening_in_the_courtyard", echo(track), 0.45)


def love_song():
    """Three minutes: four bars alone, verse, chorus, verse, chorus, middle,
    chorus, two bars to close. Every spoken line has two bars."""
    with open(os.path.join(ROOT, "data", "scenarios", "song.json"), encoding="utf-8") as f:
        scenario = json.load(f)
    song = scenario["steps"]["song"]
    chords = ["Dm", "Gm", "A", "Dm"] + OPENING_CHORDS + CHORUS_CHORDS + OPENING_CHORDS + CHORUS_CHORDS + MIDDLE_CHORDS + CHORUS_CHORDS + ["Gm", "Dm"]
    size = int(RATE * BEAT * 4 * len(chords))
    under, melody, voices = np.zeros(size), np.zeros(size), np.zeros(size)
    accompany(under, chords, list(range(12, 20)) + list(range(28, 52)))
    tune(melody, "D5 1.5  C#5 .5  D5 1  A4 1\nBb4 1  A4 .5  G4 .5  F4 1  G4 1\nE4 1.5  F4 .5  E4 1  C#4 1\nD4 4", 0)
    for bar, text in ((4, OPENING), (12, CHORUS), (20, OPENING), (28, CHORUS), (36, MIDDLE), (44, CHORUS)):
        tune(melody, text, bar, bar in (28, 44))
    tune(melody, "G4 1  A4 .5  Bb4 .5  A4 1  G4 1\nD4 4", 52)
    clips = {line["id"]: spoken(line["audio_id"]) for line in scenario["lines"]}
    talking = np.zeros(size)
    for i, line in enumerate(song["order"]):
        at = int((song["first_line_at"] + i * song["seconds_per_line"] + 0.4) * RATE)
        clip = clips[line]
        assert len(clip) / RATE < song["seconds_per_line"] - 0.8, line + " is too long"
        voices[at:at + len(clip)] += clip
        talking[max(at - RATE // 4, 0):at + len(clip) + RATE // 4] = 1
    # The music steps back while someone speaks, and swells between the lines.
    smooth = np.hanning(RATE // 2)
    talking = np.convolve(talking, smooth / smooth.sum(), "same")
    music = echo(under * (1 - 0.35 * talking) + melody * (1 - 0.62 * talking))
    music *= 0.085 / np.sqrt(np.mean(music ** 2))
    ends = np.minimum(1, (size - np.arange(size)) / (2.5 * RATE))        # It ends; it does not loop.
    ends *= np.minimum(1, np.arange(size) / (0.01 * RATE))
    track = (music + voices + 0.35 * (echo(voices) - voices)) * ends
    where = talking > 0.99
    print("       voices are %.1f dB above the music while speaking" % (20 * np.log10(np.sqrt(np.mean(voices[where] ** 2)) / np.sqrt(np.mean(music[where] ** 2)))))
    save("tonight_my_heart_is_calm", track, 0.8)


evening()
love_song()
