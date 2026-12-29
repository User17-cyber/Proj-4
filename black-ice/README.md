# BLACK ICE

A first-person thriller set at a silent listening station, 9 November 1983. You are Sayer, sent alone into a snowstorm to find out why Halyard Station stopped answering. Every country, agency, person, document and insignia in it is invented.

It takes roughly 25 minutes. There are three endings, and you can finish without killing anyone.

## Play

It needs a local web server, because browsers block game files opened straight from disk. There is nothing to build or install.

```sh
cd black-ice
node serve.js
```

Then open <http://localhost:8083>. `python3 -m http.server 8083` in the same folder works too. Use a current desktop Chrome, Edge, Firefox or Safari with hardware acceleration on.

## Controls

These are the defaults. Change any of them, including the mouse buttons, under **Controls** on the title screen or pause menu. Each action can have two keys, and your choices are saved in the browser. Esc always pauses.

| Key | Action |
|---|---|
| W A S D, mouse | Move, look |
| Shift | Sprint (loud) |
| C | Crouch (quiet, harder to see) |
| E | Interact. Hold behind an unaware guard to put them to sleep |
| F | Flashlight. Guards can see it |
| Left / right mouse | Fire / aim |
| R | Reload |
| 1, 2 | Pistol, carbine |
| H | Use a field dressing |
| Tab | Mission notes and evidence |
| Esc or P | Pause |

The amber bar shows how visible you are. A curved mark around the centre means someone is starting to notice you.

If it runs slowly, lower **Settings → Picture quality**. The game also lowers its own resolution when frames take too long.

## How it is put together

| Folder | Contents |
|---|---|
| `js/engine` | Rendering, materials, input, audio |
| `js/world` | Level loading, collision and paths, weather, effects |
| `js/actors` | Player, character animation, guards |
| `js/story` | `script.js` holds all dialogue, documents and objectives. `encounters.js` places guards. `director.js` runs the story, checkpoints and endings |
| `js/ui` | Menus and on-screen display |
| `assets` | Everything the game loads |
| `tools` | Python scripts that made the assets. Not needed to play |

`index.html?manual` stops the frame loop so that a test can step the game itself through `window.__BI`.

### Rebuilding assets

The scripts in `tools` need Python with numpy, scipy, Pillow, bpy and pyoidn, `ffmpeg`, and the source packages in [CREDITS.md](CREDITS.md). `level.py` builds geometry, `bake.py` renders the lighting, and `encode.py` compresses it. `textures.py`, `prints.py`, `chars.py` and `sound.py` make the rest.

## What is scanned and what is not

Surface textures are photo-based public-domain sets. Buildings, equipment, vehicles, weapons, clothing and terrain are modelled by script, and character bodies come from MakeHuman. They are not scans, and up close they look simpler than their surfaces.

These would improve the picture most, in order:

1. Scanned or sculpted heads and clothing for the soldiers, Quennell and Tavik.
2. Motion-captured walk, aim, reload and conversation animation. All movement is currently procedural, and faces do not lip-sync.
3. Detailed models of the pistol, carbine and gloved hands, which are always close to the camera.
4. Detailed models of the consoles, tape deck, radio and tracked carrier.
5. Recorded voice acting. The voices are synthetic.
