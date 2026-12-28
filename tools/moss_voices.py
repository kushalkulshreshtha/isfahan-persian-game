"""Makes the game's Persian voices with MOSS-TTS Local v1.5, a free model (Apache 2.0)
that runs on this computer. It needs about 18 GB of disk and a fast graphics chip.

  python tools/moss_voices.py            # Three takes of every line that has none
  python tools/moss_voices.py --takes 6  # Up to six takes of every line
  python tools/moss_voices.py --takes 8 --only hotel_r6 number_9

The takes go to builds/takes/. Then tools/pick_voices.py listens to them and puts
the best ones in the game. Needs: pip install torch torchaudio transformers soundfile

The woman copies a recording from the Mana-TTS dataset (CC0). The man copies clips
made with the free Piper voice "ganji" (CC0). Both are in tools/voice_samples/.
"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_audio import ROOT, wanted

MODEL = "OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5"
TAKES = os.path.join(ROOT, "builds", "takes")

# Persian leaves out short vowels, so the model sometimes guesses a word wrong.
# These spellings are only for the voice. The game shows the usual ones.
SPELL_WORD = {
    "اتاقتون": "اُتاقِ‌تون", "تنده": "تُنده", "هجده": "هِجدَه", "گز ": "گَز ", "نوش جون": "نوشِ جون",
    "سنتوره": "سَنتوره", "مرسی": "مِرسی", "منو ": "مِنو ", "پسته": "پِسته", "هندی‌ام": "هِندی‌اَم",
    "دست‌بافه": "دَست‌بافه", "جعبه": "جَعبه", "خروج": "خُروج",
}
SPELL_LINE = {"number_2": "دُو", "number_10": "دَه",
              "song_s2": "ماه، روی پشتِ بومه"}
# Words that only come out right in a sentence. The part before the first pause is kept.
FIRST_PART = {"menu_turk": "قهوه تُرک، لطفاً.", "menu_dugh": "دوغ، لطفاً.", "sign_gaz": "گَزِ فیروزه، لطفاً."}
SHORT = 12      # Left alone with a word or two, the model rambles on. So it says those three times.


def to_say(audio_id, text):
    if audio_id in SPELL_LINE:
        return SPELL_LINE[audio_id]
    for word, spelling in SPELL_WORD.items():
        text = text.replace(word, spelling)
    if audio_id.startswith(("number_9", "price_thousand_9", "price_million_9")):
        text = text.replace("نه", "نُه", 1)      # Nine. Without the mark it reads as "no".
    return text


def pieces(sound, rate):
    """Cuts a sound at its pauses."""
    import numpy as np
    window = int(rate * .02)
    loudness = np.sqrt(np.convolve(sound ** 2, np.ones(window) / window, "same"))
    loud = np.flatnonzero(loudness > loudness.max() * .04)
    cuts = np.flatnonzero(np.diff(loud) > rate * .16)
    starts, ends = np.append(loud[0], loud[cuts + 1]), np.append(loud[cuts], loud[-1])
    pad = int(rate * .07)
    return [sound[max(a - pad, 0):b + pad] for a, b in zip(starts, ends) if b - a > rate * .15]


def unique():
    """Lines with the same words and voice share their takes: {first id: [ids]}."""
    groups = {}
    for audio_id, clip in wanted().items():
        groups.setdefault((to_say(audio_id, clip[0]), clip[1]), []).append(audio_id)
    return {ids[0]: ids for ids in groups.values()}


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--takes", type=int, default=3)
    options.add_argument("--only", nargs="*")
    options = options.parse_args()
    clips = wanted()
    os.makedirs(TAKES, exist_ok=True)
    path = lambda i, take, piece="": os.path.join(TAKES, "%s__%d%s.wav" % (i, take, piece))
    # All first takes come before the second ones, so stopping early still leaves every line.
    jobs = [(i, take) for take in range(1, options.takes + 1) for i in unique()
            if (not options.only or i in options.only) and not os.path.exists(path(i, take)) and not os.path.exists(path(i, take, "a"))]
    print(len(jobs), "takes to make", flush=True)
    if not jobs:
        return

    import soundfile as sf, torch, torchaudio
    from transformers import AutoModel, AutoProcessor

    def load(path, **_):
        """Reads sound without ffmpeg, which torchaudio would need. The model wants stereo."""
        sound, rate = sf.read(path, dtype="float32", always_2d=True)
        return torch.from_numpy(sound.T.copy()).repeat(3 - min(2, sound.shape[1]), 1)[:2], rate
    torchaudio.load = load

    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    processor = AutoProcessor.from_pretrained(MODEL, trust_remote_code=True)
    model = AutoModel.from_pretrained(MODEL, trust_remote_code=True, attn_implementation="sdpa", dtype=torch.bfloat16).to(device).eval()
    rate = processor.model_config.sampling_rate
    with torch.no_grad():
        samples = {who: processor.encode_audios_from_path(os.path.join(ROOT, "tools", "voice_samples", who + ".wav"))[0] for who in ("woman", "man")}
        for n, (i, take) in enumerate(jobs):
            text, who = to_say(i, clips[i][0]), clips[i][1]
            short = len(clips[i][0]) <= SHORT
            if i in FIRST_PART:
                text = FIRST_PART[i]
            elif short:
                text = " ".join([text if text[-1] in "؟!." else text + "."] * 3)
            start = time.time()
            torch.manual_seed(take)
            batch = processor([[processor.build_user_message(text=text, reference=[samples[who]], language="Persian")]], mode="generation")
            # 12.5 steps make a second. A take that runs far too long is a bad one anyway.
            out = model.generate(input_ids=batch["input_ids"].to(device), attention_mask=batch["attention_mask"].to(device),
                                 max_new_tokens=50 + 3 * len(text), do_sample=True, audio_temperature=1.7, audio_top_p=.8,
                                 audio_top_k=25, audio_repetition_penalty=1.0)
            try:
                sound = processor.decode(out)[0].audio_codes_list[0].float().cpu().numpy().mean(0)
            except (IndexError, AttributeError) as error:
                print("no sound for", i, take, repr(error), flush=True)
                continue
            if short:
                for letter, piece in zip("a" if i in FIRST_PART else "abcde", pieces(sound, rate)):
                    sf.write(path(i, take, letter), piece, rate)
            else:
                sf.write(path(i, take), sound, rate)
            print("%d/%d %s take %d: %.1f s of speech in %.0f s" % (n + 1, len(jobs), i, take, len(sound) / rate, time.time() - start), flush=True)


if __name__ == "__main__":
    main()
