# Kettle Island

A snowy storm night in a cozy cottage built in blender

[![A log cabin with lit windows on a rocky island, seen from the frozen lake as a snowstorm comes in](pictures/small/storm-from-the-ice.jpg)](pictures/storm-from-the-ice.png)

**Walk around it in your browser: https://satejp10.github.io/kettle-island/**

A small rocky island in a frozen lake, with a log cabin, a weather hut, a boathouse, a dock, a footbridge and a camp fire. It comes in three kinds of weather: an aurora night, first light, and a storm coming in. It was modelled and lit in Blender with Python scripts, then turned into a web page where you guide a small figure with a lantern over the ice and up the stairs to the weather hut, see it through its eyes, or look at it all from above. There is nothing to win and nothing to lose. A wolf keeps to its own tracks round the island.

[![The island from above under an aurora, with lit windows, a camp fire and green light on the ice](pictures/small/aurora-night-from-above.jpg)](pictures/aurora-night-from-above.png)

## Controls

| | Computer | Phone or tablet |
|---|---|---|
| Walk | W A S D or the arrows, Shift to run. Or click a place to go there, twice to run | Left thumb, push further to run. Or tap a place to go there, twice to run |
| Look | Drag to turn and tip the view, or Q and E. Scroll to come closer | Drag on the right half, pinch to come closer |
| First person, or from behind | The round button with the figure or the eye, or V. In first person, drag to look, or click once and move the mouse (Esc lets it go), and the left and right arrows turn | The round button with the figure or the eye. In first person, the right thumb looks |
| From above | The crow, or H. Drag to turn, scroll to come closer, click a place to stand there | The crow. Drag to turn, pinch to come closer, tap a place to stand there |
| Tilt-shift, the blur that makes the island look like a small model | From behind and from above, on at first. The round button with the cabin, or T | The round button with the cabin |
| Weather | The dial, or 1, 2, 3 | The dial |

It needs a browser with WebGL 2: Chrome, Edge, Firefox or Safari from the last three years or so. The download is about 12 MB. The page picks how fine the picture is from the graphics chip, and makes it simpler if it runs slowly. To choose it yourself, add `?quality=high`, `medium`, `low` or `basic` to the address. `?view=eyes` starts in first person.

## What is in here

| Folder | |
|---|---|
| `docs/` | the website, ready to host as it is. No build step, no server code, no code library |
| `blender/` | the Blender file and the Python scripts that build it |
| `source/` | the scripts that turn the Blender scene into the website's `world.png`, and their tests |
| `pictures/` | six finished pictures (2560 x 1440), two pictures of the web page, and the rough first looks |

Inside `docs/`:

| | |
|---|---|
| `index.html` | the page, its few controls and their drawings |
| `js/main.js` | loading, controls, cameras, change of weather |
| `js/walk.js` | where one can walk and the way there, the wolf, the crows |
| `js/person.js`, `js/follow.js` | the figure, its shape and its walk, and the view that follows it |
| `js/scene.js`, `js/glsl.js` | the drawing, written directly for WebGL 2 |
| `js/load.js`, `js/maths.js` | unpacking the world, small helpers |
| `world.png` | the island itself. It looks like grey noise because it is not a picture: models, light and the walking map are packed into it, since every web host serves pictures untouched |
| `view.jpg`, `preview.jpg`, `icon.svg` | the picture shown while loading, the one for shared links, the tab icon |
| `font/` | the lettering |

## Run it on your own computer

```
cd docs
python3 -m http.server
```

Then open `http://localhost:8000`. Opening `index.html` by double-clicking doesn't work, because browsers don't let a page read the files next to it that way.

## Host it

On GitHub Pages: Settings, then Pages, then "Deploy from a branch" with the `main` branch and the `/docs` folder. Any other web host works too: copy what is in `docs/` to it. If the address is not `satejp10.github.io/kettle-island`, change it in the two `og:` lines near the top of `docs/index.html`, so that shared links show their picture.

## The Blender scene

`blender/kettle-island.blend` holds six scenes: three looks, each from above and from eye height. Pick one in the scene menu at the top right, press Numpad 0 for its camera, then F12 to render. It uses Cycles and was made with Blender 5.3.1.

Everything in it comes from the scripts, with no image files. To build it again without opening Blender:

```
pip install bpy==5.3.1 scipy pillow                      # Python 3.13
cd blender
python3 scene.py                                         # builds out/scene.blend
python3 looks.py out/scene.blend out/all-six.blend       # adds the light and weather, one scene for each picture
python3 looks.py out/scene.blend out/storm.png storm 2560 40 eye    # or renders one picture: aurora, first_light or storm; high or eye
./render_all.sh                                          # or all six, about six minutes each on four processor cores
```

`scene.py` puts the place together, `trees.py` and `houses.py` grow what stands on it, `mats.py` has the materials, `looks.py` the light, weather and cameras, and `lib.py` the helpers.

## Building the website's world again

Only needed after a change to the scene. The code in `docs/js` is written by hand and needs no build.

```
pip install bpy==5.3.1 scipy pillow embreex fast_simplification
cd source
./all.sh                 # about two and a half minutes; ./all.sh light skips the models
```

This writes `docs/world.png`. Everything in between lands in `source/work/`, which git ignores. It has only been run on Linux. On Windows, use WSL.

| Step | |
|---|---|
| `lut.py` | the colours, taken from Blender's own AgX view |
| `geom.py`, `plants.py`, `beasts.py` | the shapes, with trees in four sizes, and the wolf, crows and walker |
| `world.py` | everything put in its place, the far country thinned out |
| `bake.py` | light, followed ray by ray for all three looks at once |
| `nav.py` | where one can walk |
| `pack.py` | all of it squeezed into one picture file |

## Tests

```
cd source/tests
node tw.mjs              # walks to every place, 400 random walks, chases the wolf. Needs only Node 22 or newer
node play.mjs            # sends the figure to every place, walking and running, and checks its feet and the view. Needs only Node
python3 serve.py         # hosts the page as GitHub Pages does, checks that every file arrives. Needs only Python
npm install && ./draw.sh desk.mjs    # the page's own code with pretend keys and mouse. Needs xvfb
```

Not tested: the page was made on a computer with no browser and no graphics card. Its code, drawing and walking were checked there, but how smoothly it runs on a real computer or phone is not known.

## Licences and credits

- The island, its models, light, drawings and code were made for this project. No outside models, textures, pictures or sounds are used.
- The mood is inspired by the game The Long Dark. This is an unofficial project with no connection to the game or its makers, and nothing from the game is in it.
- The lettering is National Park, copyright 2025 The National Park Project Authors (https://github.com/benhoepner/National-Park), under the SIL Open Font License 1.1. `docs/font/OFL.txt` has the licence. The file here holds only the letters the page needs.
- The sky, the clouds and the cracks in the ice use gradient noise that follows the one in Blender's Cycles renderer (Apache License 2.0), written anew here, with Bob Jenkins' public domain hash. The colours go through a table worked out with Blender's AgX view.
- No licence is set for the rest yet.
