"""Makes builds/review/: a page where Persian speakers can hear and check every
line in the game. Run it again after changing any Persian.
  python3 tools/make_review_page.py
"""
import base64, json, os, shutil
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "builds", "review")
load = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
# Lines the writer of the game's brief did not supply, so they need the most care.
NEW = {"مستقیم برین، بعد سمت چپ.", "فرش نگین"}
ORDER = "song cafe shake gaz restaurant directions photo carriage taxi ticket_atashgah concert rugs hotel".split()
groups, used = [], set()


def row(who, fa, tr, en, formal, clip, new=False):
    has = os.path.exists(os.path.join(ROOT, "audio", "phrases", clip + ".mp3"))
    if has:
        used.add(clip)
    return {"who": who, "fa": fa, "tr": tr, "en": en, "formal": formal if formal != fa else "", "clip": clip if has else "", "new": new}


menu, seen = [], set()
for id in ORDER:
    s = load("data/scenarios/%s.json" % id)
    groups.append({"title": s["title"] + (" (a poem written for the game)" if id == "song" else ""), "rows": [
        row(s["speakers"][l["speaker"]], l["colloquial"], l["translit"], l["english"], l["formal"], l["audio_id"], id == "song" or l["colloquial"] in NEW) for l in s["lines"]]})
    for m in s.get("menu", []):
        if "audio_id" in m and m["audio_id"] not in seen:
            seen.add(m["audio_id"])
            menu.append(row("", m["persian"], m["translit"], m["english"], "", m["audio_id"]))
phrases = load("data/phrases.json")
groups.append({"title": "Food, drinks and places", "rows": menu})
groups.append({"title": "Signs", "rows": [row("", v["persian"], v["translit"], v["english"], "", "sign_" + k, v["persian"] in NEW) for k, v in load("data/signs.json").items()]})
common = [row("", phrases["sorry"]["colloquial"], phrases["sorry"]["translit"], "Sorry? (when a reply doesn't fit)", "", "barista_sorry")]
for key, n, clip in (("price", "15", "price_thousand_15"), ("price_million", "5", "price_million_5_man")):
    if n not in phrases["numbers"]:
        continue
    fill = lambda t, field: t.replace("{n}", phrases["numbers"][n][field] if field != "en" else n)
    common.append(row("", fill(phrases[key]["colloquial"], "persian"), fill(phrases[key]["translit"], "translit"), fill(phrases[key]["english"], "en"), fill(phrases[key]["formal"], "persian"), clip))
groups.append({"title": "Prices and numbers", "rows": common + [row("", w["persian"], w["translit"], n, "", "number_" + n) for n, w in sorted(phrases["numbers"].items(), key=lambda x: int(x[0]))]})
count = 0
for g in groups:
    for r in g["rows"]:
        count += 1
        r["n"] = count
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)


def packed(path, kind):
    """A file written into the page itself, so the page is one file that is easy to share."""
    with open(path, "rb") as f:
        return "data:%s;base64,%s" % (kind, base64.b64encode(f.read()).decode())


sounds = json.dumps({clip: packed(os.path.join(ROOT, "audio", "phrases", clip + ".mp3"), "audio/mpeg") for clip in sorted(used)})
page = open(os.path.join(ROOT, "tools", "review_page.html"), encoding="utf-8").read()
data = json.dumps(groups, ensure_ascii=False).replace("</", "<\\/")
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page.replace("/*DATA*/[]", data).replace("COUNT", str(count))
    .replace("/*SOUNDS*/{}", sounds).replace("hero.jpg", packed(os.path.join(ROOT, "tools", "review_hero.jpg"), "image/jpeg")))
print(count, "lines,", len(used), "clips; no clip:", [r["fa"] for g in groups for r in g["rows"] if not r["clip"]], "; new:", [r["n"] for g in groups for r in g["rows"] if r["new"]])
