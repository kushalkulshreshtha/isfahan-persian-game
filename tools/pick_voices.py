"""Listens to every take in builds/takes/ and puts the best one of each line in the game.

  python tools/pick_voices.py          # Listen to new takes and show the doubtful lines
  python tools/pick_voices.py --save   # Also write audio/phrases/ and audio/manifest.json

Listening uses Azure speech recognition (its free tier is enough), with
AZURE_SPEECH_KEY and AZURE_SPEECH_REGION from the environment. It only checks that
the words can be understood. Whether a voice sounds natural needs a person.
"""
import argparse, difflib, glob, json, os, re, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_audio import OUT, ROOT, load, wanted
from moss_voices import TAKES, unique

HEARD = os.path.join(TAKES, "heard.json")
CHOICES = os.path.join(ROOT, "tools", "voice_choices.json")     # Takes a person preferred: {line: take}
DIGITS = {n: w["persian"] for n, w in load("phrases.json")["numbers"].items()}


# The speech service writes spoken forms the bookish way, so those count as the same.
SAME = {"یه": "یک", "باشه": "باشد", "داره": "دارد", "صبحونه": "صبحانه", "رو": "را", "مرسی": "میرسی",
        "بلیط": "بلیت", "خونه": "خانه", "می‌دونه": "می‌داند", "می‌مونه": "می‌ماند", "ابریشمه": "ابریشم است", "جون": "جان", "قرمه": "قورمه"}


def clean(text):
    """Only the letters, so spaces and spelling marks don't count as mistakes."""
    text = re.sub(r"\d+", lambda n: DIGITS.get(str(int(n.group())), n.group()), text)
    text = text.replace("ي", "ی").replace("ك", "ک").replace("تومان", "تومن")
    text = re.sub(r"[\w\u200c]+", lambda w: SAME.get(w.group(), w.group()), text)
    return re.sub(r"[^\w]|[\u064b-\u0652]", "", text)


def listen(path):
    with tempfile.TemporaryDirectory() as folder:
        small = os.path.join(folder, "a.wav")
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", path, small], check=True)
        with open(small, "rb") as f:
            data = f.read()
    request = urllib.request.Request(
        "https://%s.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1?language=fa-IR&format=detailed" % os.environ["AZURE_SPEECH_REGION"],
        data, {"Ocp-Apim-Subscription-Key": os.environ["AZURE_SPEECH_KEY"], "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000"})
    for wait in (5, 20, 60, 0):
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                best = (json.load(reply).get("NBest") or [{}])[0]
            return {"text": best.get("Lexical", ""), "sure": best.get("Confidence", 0)}
        except OSError as error:
            print("trying again:", getattr(error, "code", type(error).__name__), flush=True)
            time.sleep(wait)
    sys.exit("The speech service did not answer")


def trimmed(path):
    """The take without the silence around it, at an even loudness."""
    import numpy as np, soundfile as sf
    sound, rate = sf.read(path)
    window = int(rate * .02)
    loudness = np.sqrt(np.convolve(sound ** 2, np.ones(window) / window, "same"))
    loud = np.flatnonzero(loudness > max(loudness.max() * .03, 1e-4))
    sound = sound[max(loud[0] - int(rate * .06), 0):loud[-1] + int(rate * .15)]
    speech = np.sqrt(np.mean(sound[np.abs(sound) > np.abs(sound).max() * .05] ** 2))
    sound = sound * min(.16 / speech, .95 / np.abs(sound).max())
    fade = int(rate * .01)
    sound[:fade] *= np.linspace(0, 1, fade)
    sound[-fade:] *= np.linspace(1, 0, fade)
    return sound, rate


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--save", action="store_true")
    options = options.parse_args()
    clips, groups = wanted(), unique()
    heard = json.load(open(HEARD)) if os.path.exists(HEARD) else {}
    choices = json.load(open(CHOICES)) if os.path.exists(CHOICES) else {}
    best, doubtful = {}, []
    for i in groups:
        takes = []
        for path in sorted(glob.glob(os.path.join(TAKES, i + "__*.wav"))):
            name = os.path.basename(path)[:-4]
            sound, rate = trimmed(path)
            if name not in heard:
                heard[name] = listen(path)
                with open(HEARD, "w") as f:
                    json.dump(heard, f, ensure_ascii=False, indent=1)
                time.sleep(.5)
            match = difflib.SequenceMatcher(None, clean(clips[i][0]), clean(heard[name]["text"]), False).ratio()
            takes.append({"take": name.split("__")[1], "match": match, "sure": heard[name]["sure"],
                          "text": heard[name]["text"], "seconds": len(sound) / rate, "path": path})
        if not takes:
            sys.exit("No take of %s yet. Run tools/moss_voices.py first." % i)
        # A take much longer than its siblings has extra words or a long pause in it.
        usual = sorted(t["seconds"] for t in takes)[(len(takes) - 1) // 2]
        score = lambda t: t["match"] + .15 * t["sure"] - .3 * max(0, abs(t["seconds"] / usual - 1) - .25)
        best[i] = next((t for t in takes if t["take"] == str(choices.get(i))), None) or max(takes, key=score)
        if best[i]["match"] < .9:
            doubtful.append(i)
            print("%-30s %s\n    %s" % (i, clips[i][0], "\n    ".join("%s take %s  %.2f  %.1f s  %s" % ("*" if t is best[i] else " ", t["take"], t["match"], t["seconds"], t["text"]) for t in takes)))
    print("%d different lines, average match %.3f, %d doubtful:" % (len(best), sum(t["match"] for t in best.values()) / len(best), len(doubtful)), *doubtful)
    if options.save:
        import soundfile as sf
        for i, ids in groups.items():
            sound, rate = trimmed(best[i]["path"])
            for audio_id in ids:
                sf.write(os.path.join(OUT, audio_id + ".mp3"), sound, rate, format="MP3", subtype="MPEG_LAYER_III")
        with open(os.path.join(ROOT, "audio", "manifest.json"), "w", encoding="utf-8") as f:
            json.dump({i: "audio/phrases/%s.mp3" % i for i in clips}, f, indent=1)
        print("saved", len(clips), "clips")


if __name__ == "__main__":
    main()
