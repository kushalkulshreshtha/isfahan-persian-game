# Helping with Isfahan

Thank you! There are two ways to help, and the first needs no coding.

## Correct the Persian

This is the help the game needs most. **No fluent speaker has checked the lines yet**, and an AI wrote some of them. [persian_doubts.md](persian_doubts.md) lists the ones to look at first, and [persian_to_review.md](persian_to_review.md) lists them all.

**Easiest:** open an issue with the "Persian correction" form. Say which line sounds wrong and what you would say instead.

**Or change it yourself, in the browser:**

1. Open the conversation's file in `data/scenarios/`, such as `cafe.json`, and press the pencil button.
2. Find the line and correct it. Each line has these fields:
   - `colloquial`: what people really say in Tehran. This is what players learn.
   - `translit`: how it sounds in Latin letters (ā as in "father", a as in "cat", gh for ق and غ, kh for خ).
   - `english`: a natural translation.
   - `formal`: the written form.
   - `needs_review`: change it to `false` only if you speak Persian fluently and the line is right.
3. Press "Commit changes" and open a pull request. Say where you're from if you like, since usage varies.

If you change `colloquial`, say so in the pull request, because the recording has to be made again.

Please keep the lines polite and everyday. If two speakers disagree, we'll talk it over in the pull request.

## Change the game

You need [Godot 4.8](https://godotengine.org/download). Get the project, then let Godot prepare the files once:

```bash
godot --headless --import
```

Then start it with `godot --path .`. The [README](README.md) says where everything is.

A few rules keep the project healthy:

- **Everything is made for the game.** The models, textures and sounds come from the scripts in `tools/`. Change the script, not only its result. Please don't add downloaded models, pictures, music or lyrics.
- **No real brands or business names.** Shops use the invented names in `data/signs.json`.
- **Respect the places and people.** Mosques and the fire temple are there to admire. People dress as they would in public in Iran.
- **Never put a key or password in a file.** The voice tool reads its key from the environment.
- **Think of phones.** The Android app should stay under 150 MB and run smoothly.
- **Keep it simple.** Short, readable code with a comment where Godot does something surprising.

Before you open a pull request, run the tests:

```bash
tools/test.sh
```

They play every conversation, including all the wrong answers, and take several minutes.

## Licence of your work

By opening a pull request you agree to share your work under the same licences as the game: MIT for code, and CC BY 4.0 for lines, art and sound. [CREDITS.md](CREDITS.md) explains.
