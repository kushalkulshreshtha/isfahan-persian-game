# Isfahan

![The square in Isfahan, as seen in the game](tools/review_hero.jpg)

A free-roam 3D game for learning spoken Persian. Built with Godot 4.8 and GDScript.

**The Persian has not been checked by a fluent speaker yet.** If a line sounds wrong to you, please tell us: [CONTRIBUTING.md](CONTRIBUTING.md) explains how, with no coding needed.

## Play it

```bash
godot --headless --import   # Only the first time
godot --path .
```

WASD to walk, mouse to look, Shift to jog, E to interact, M for the map, Tab for the phone, Esc to free the mouse.

## Where things are

- `data/`: zones, gates, spawns, signs and all English UI text. `data/world.json` is the place to move a gate or add a zone.
- `data/scenarios/`: one file per conversation, with its lines, menu and steps. `data/phrases.json` has the numbers and shared phrases, `data/prices.json` the prices.
- `scripts/dialogue/`: plays the conversations. `DialogueProvider` is the part an AI version would replace.
- `scenes/main.tscn`: the player, camera and HUD. `scripts/main.gd` swaps zones underneath them.
- `scripts/zones/`: one script per zone, on top of the shared `zone.gd` and `gate.gd`.
- A new taxi destination is one more entry in the `menu` of `data/scenarios/taxi.json` plus its zone. `scripts/zones/drive.gd` is the street, `scripts/zones/hill.gd` the hill.
- `scripts/player/`, `scripts/ui/`: movement, camera, HUD and touch controls.
- `tools/debug/`: the automated playthrough and the screenshot tool.

## Regenerate every asset

```bash
tools/assets/build_all.sh
```

This needs Blender on the command line. Each script in `tools/assets/` makes one family of things: `textures.py` (surfaces), `arcade_kit.py`, `landmarks.py`, `garden_kit.py`, `people.py` (characters and their movements), `carriage_kit.py`, `bazaar_kit.py`, `interior_kit.py`, `concert_kit.py`, `city_kit.py` (the taxi street and the fire temple) and `icon.py`. `symbol_font.py` makes the few signs Vazirmatn lacks. `assets/palette.json` holds the colours and `data/materials.json` says how each surface looks. `assets/manifest.json` lists every asset, its script and its file: point an `output` at another file to swap a model.

## Sounds and voices

```bash
blender --background --python tools/generate_sounds.py
```

makes the effects and placeholder music. Only the concert has background sound. To give another place one, put a file in `audio/effects/` and add `"sound": "its_name"` to that zone in `data/world.json`. The game works without any voices.

The voices are computer-made with [MOSS-TTS Local v1.5](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5), a free model (Apache 2.0) that runs on your own computer:

```bash
python3 tools/generate_audio.py --list   # Every Persian line and who says it
python tools/moss_voices.py              # Make three takes of each line
python tools/pick_voices.py --save       # Keep the clearest take of each
```

If a word comes out wrong, give the voice another spelling in `tools/moss_voices.py`. If the wrong take was kept, write the better one in `tools/voice_choices.json`, such as `{"hotel_r6": "2"}`. `pick_voices.py` checks the takes with Azure speech recognition, so it needs `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` in the environment. The two sample voices are in `tools/voice_samples/`: the woman is a recording from the Mana-TTS dataset (CC0), the man was made with the Piper voice "ganji" (CC0).

The concert plays `audio/music/evening_in_the_courtyard.wav`, an original piece written in `tools/generate_music.py`. That script also makes the love song, whose words are in `data/scenarios/song.json`: after changing a line, make its voice clip again and then run the script. To use another recording, put it in `audio/music/` and change the file name in `audio/music/manifest.json`.

## Test it

`tools/test.sh` runs everything below.

```bash
godot --headless res://tools/debug/smoke_test.tscn
```

Play all the conversations, giving every wrong answer first. Add a folder to
get a picture of each page:

```bash
godot --headless res://tools/debug/play_all.tscn
godot res://tools/debug/play_all.tscn -- /tmp/pictures
```

Tests save to their own file, never to your real progress.

## Build the web version

```bash
mkdir -p builds/web
godot --headless --export-release Web builds/web/index.html
```

## Build for Android

This needs Java 17 and the Android SDK, with their paths set in Godot's editor settings.

```bash
mkdir -p builds/android
godot --headless --export-debug Android builds/android/isfahan.apk
```

The "Phone test" export makes a second app that visits the heaviest views and prints their frame rates (`tools/debug/phone_tour.gd`).

## Licences

The code is under the [MIT licence](LICENSE). The lines, art and sound are under [CC BY 4.0](LICENSE-CONTENT). [CREDITS.md](CREDITS.md) lists what comes from other people, such as the Vazirmatn font, and how AI was used.
