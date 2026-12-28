"""Makes one voice clip for every Persian line, using a speech service.

  python3 tools/generate_audio.py --list     # What is needed; contacts nobody
  python3 tools/generate_audio.py            # Make the missing clips
  python3 tools/generate_audio.py --only restaurant_w1   # Make one again

Keys are read from the environment, never from a file in this project:
  AZURE_SPEECH_KEY and AZURE_SPEECH_REGION, or ELEVENLABS_API_KEY.
Clips are MP3, because Godot plays it and both services make it.
"""
import argparse, glob, http.client, itertools, json, os, sys, time, urllib.error, urllib.request
from xml.sax.saxutils import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "audio", "phrases")
AZURE_VOICES = {"woman": "fa-IR-DilaraNeural", "man": "fa-IR-FaridNeural"}


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def wanted():
    """Every clip the game may ask for: {audio_id: (text, voice)}."""
    clips, phrases = {}, load("phrases.json")
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "scenarios", "*.json"))):
        with open(path, encoding="utf-8") as f:
            scenario = json.load(f)
        menu = scenario.get("menu", [])
        # The player has the man's voice; each scenario says what the others have.
        voice_of = lambda speaker: scenario["voices"].get(speaker, "man")
        seller = next(s for s in scenario["speakers"] if s != "player")
        for line in scenario["lines"]:
            clips[line["audio_id"]] = (line["colloquial"], voice_of(line["speaker"]), line.get("rate", "-8%"))
            if "pattern" in line:
                # Every way to fill in the blanks, such as each dish with each drink.
                step = next(t for t in scenario["steps"].values() if t["kind"] == "order" and t["line"] == line["id"])
                for items in itertools.product(*[[m for m in menu if m["kind"] == kind] for kind in step["pick"]]):
                    text = line["pattern"]["colloquial"]
                    for m in items:
                        text = text.replace("{%s}" % m["kind"], m.get("order", m)["persian"])
                    clips["_".join([line["audio_id"]] + [m["id"] for m in items])] = (text, "man")
        for item in (m for m in menu if "audio_id" in m):
            clips[item["audio_id"]] = (item["persian"], voice_of(seller))
        if scenario["id"] != "song":         # Nobody can say anything wrong there.
            clips[seller + "_sorry"] = (phrases["sorry"]["colloquial"], voice_of(seller))
    for n, word in phrases["numbers"].items():
        text = phrases["price"]["colloquial"].replace("{n}", word["persian"])
        clips["price_thousand_" + n] = (text, "woman")
        clips["price_thousand_%s_man" % n] = (text, "man")
        text = phrases["price_million"]["colloquial"].replace("{n}", word["persian"])
        clips["price_million_%s_man" % n] = (text, "man")
        clips["number_" + n] = (word["persian"], "man")
    for i, sign in load("signs.json").items():
        clips["sign_" + i] = (sign["persian"], "woman")
    return clips


def azure(text, voice, rate="-8%"):
    region = os.environ["AZURE_SPEECH_REGION"]
    body = '<speak version="1.0" xml:lang="fa-IR"><voice name="%s"><prosody rate="%s">%s</prosody></voice></speak>' % (AZURE_VOICES[voice], rate, escape(text))
    return urllib.request.Request("https://%s.tts.speech.microsoft.com/cognitiveservices/v1" % region, body.encode("utf-8"), {
        "Ocp-Apim-Subscription-Key": os.environ["AZURE_SPEECH_KEY"], "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3", "User-Agent": "game-audio-script"})


def elevenlabs(text, voice, rate=""):
    # Voice ids differ per account, so they come from the environment too.
    voice_id = os.environ["ELEVENLABS_VOICE_" + voice.upper()]
    body = json.dumps({"text": text, "model_id": "eleven_v3"}).encode("utf-8")
    return urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_64" % voice_id, body,
                                  {"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})


def fetch(service, name, clip):
    """One clip. Tries again when the connection drops or the service is busy."""
    for wait in (5, 20, 60, 0):
        try:
            with urllib.request.urlopen(service(*clip), timeout=60) as reply:
                return reply.read()
        except urllib.error.HTTPError as error:
            problem = "%s %s" % (error.code, error.reason)
            if error.code != 429 and error.code < 500:
                break           # Such as a wrong key: trying again won't help.
        except (OSError, http.client.HTTPException) as error:
            problem = type(error).__name__
        if wait:
            print("trying %s again: %s" % (name, problem), flush=True)
            time.sleep(wait)
    sys.exit("%s refused %s: %s" % (service.__name__, name, problem))


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--list", action="store_true")
    options.add_argument("--only")
    options = options.parse_args()
    clips = wanted()
    if options.only and options.only not in clips:
        sys.exit("There is no line called " + options.only)
    exists = lambda i: os.path.exists(os.path.join(OUT, i + ".mp3"))
    todo = [options.only] if options.only else [i for i in clips if not exists(i)]
    if options.list:
        for i in todo:
            print("%-38s %-6s %s" % (i, clips[i][1], clips[i][0]))
    print("%d lines, %d still to make, %d characters" % (len(clips), len(todo), sum(len(clips[i][0]) for i in todo)))
    if options.list:
        return
    if os.environ.get("AZURE_SPEECH_KEY") and os.environ.get("AZURE_SPEECH_REGION"):
        service = azure
    elif os.environ.get("ELEVENLABS_API_KEY"):
        service = elevenlabs
    else:
        print("No speech key is set, so nothing was made. The game works with subtitles only.")
        return
    os.makedirs(OUT, exist_ok=True)
    for i in todo:
        sound = fetch(service, i, clips[i])
        with open(os.path.join(OUT, i + ".mp3"), "wb") as f:
            f.write(sound)
        print("made", i, flush=True)
        time.sleep(3.2)         # Azure's free tier allows 20 lines a minute.
    with open(os.path.join(ROOT, "audio", "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({i: "audio/phrases/%s.mp3" % i for i in clips if exists(i)}, f, indent=1)


if __name__ == "__main__":
    main()
