# Multilingual Birthday Cake 🎂

A generative typographic animation written in pure Python. A three-tier cake — plate, icing drips, filling and cherries included — is sculpted entirely out of "Happy Birthday" greetings in **26 languages**. The candles flicker, get blown out one by one (leaving real smoke trails), the cake is eaten bite by bite, and the show ends with confetti.

![Preview](docs/preview.png)

## Features

- **Typographic geometry** – scanlines and span intersections turn the cake silhouette into justified rows of text, with rounded tier corners.
- **26 languages, 10+ scripts** – Latin, Cyrillic, Greek, Hangul, Kanji/Hanzi, Devanagari, Thai, Arabic, Hebrew, Persian (Azerbaijani included).
- **Hand-tuned colour system** – three ready-made themes, soft cylindrical shading, ivory icing drips, golden filling and a champagne plate.
- **Living flames** – eased flicker, teardrop flame shapes and a smooth multi-ring glow that sits *behind* the text.
- **Blow-out & smoke** – flames lean and die out left to right; smoke puffs drift upward with sinusoidal turbulence.
- **Bite & dissolve** – radial bites devour the cake until the plate dissolves, followed by a confetti finale.
- **Polished scene** – gradient night sky, twinkling stars, animated title with an optional name.
- **Interactive** – replay, theme switching and pause from the keyboard.
- **Zero dependencies** – only the standard library (`tkinter`, `math`, `random`, `argparse`, `dataclasses`).
- **Screen-aware** – the window auto-scales on small displays (`--scale` to override).

## Themes

![Themes](docs/themes.png)

| Theme    | Palette                                  |
| -------- | ---------------------------------------- |
| `aurora` | azure · teal · mint on midnight blue (default) |
| `royal`  | violet · lavender on deep aubergine      |
| `sunset` | vermilion · orange · apricot on dark wine |

## How to run

Requires **Python 3.8+** with Tkinter (bundled with the official Windows/macOS installers; on Debian/Ubuntu install `python3-tk`).

```bash
python birthday.py
python birthday.py --name "Nurlan" --theme royal
python birthday.py --seed 42 --scale 0.8
```

| Option    | Description                                          |
| --------- | ---------------------------------------------------- |
| `--name`  | Name shown under "Happy Birthday" (optional)         |
| `--theme` | `aurora`, `royal` or `sunset`                        |
| `--seed`  | Seed for the text layout (same seed = same cake)     |
| `--scale` | Window scale 0.5–2.0 (default: auto-fit the screen)  |

## Controls

| Key           | Action                                   |
| ------------- | ---------------------------------------- |
| `SPACE` / `R` | Replay with a freshly generated layout   |
| `T`           | Cycle colour themes                      |
| `P`           | Pause / resume                           |
| `ESC` / `Q`   | Quit                                     |

## Code structure

`birthday.py` is a single file organised in clear layers:

1. **Configuration** – canvas size, timeline constants, phrases.
2. **Colour & themes** – helpers (`mix`, `hexcol`) and the `Theme` dataclass.
3. **Geometry** – `Tier` description of the cake and silhouette spans.
4. **Fonts & `Gfx`** – font cache and a canvas wrapper that handles the screen scale.
5. **Layout** – `build_layout()` produces immutable `Glyph` objects; `glyph_color()` styles them.
6. **`Scene`** – one run of the animation (flames, smoke, bites, stars, confetti).
7. **`App`** – window, keyboard, timing loop and replay logic.

## Notes

- Text shaping and right-to-left rendering (Arabic, Persian, Hebrew) are provided by your Tk build; Tk 8.6 on current Windows, macOS and Linux renders them correctly.
- The first font found among Arial / Segoe UI / Helvetica Neue / Noto Sans / Liberation Sans / DejaVu Sans is used; the OS falls back per glyph for scripts the font lacks.
