# Running a project to show it

A README picture of a program shows the program. This is how to get one safely.

## Before you run anything

1. Whose code is it? The user's own project: go on. Someone else's: read the start and install scripts first, and ask before running.
2. Read what the command does: `package.json` scripts, Makefile, Dockerfile, post-install hooks.
3. Ask first when it needs a large download, a paid API, a new account, real credentials, a database that holds real data, or changes outside the project folder.
4. Never open or print `.env`. Work from `.env.example`. If a key is required, the user sets it themselves.
5. Install into the project (a venv, `node_modules`), never system-wide. Afterwards stop what you started, and leave no build files in the commit.

## Start it

Use the commands the project declares. `run.py project .` lists them. Start servers in the background, wait until the port answers, then continue.

If a declared command fails, that is a finding: the README would have been wrong too. Tell the user. Fix the README instructions, not the project, unless asked.

## Capture

| Type | What to capture | How |
| - | - | - |
| Web app | the screen where the main job is done, filled with sample data | `run.py shoot http://localhost:3000/path art/app.png --w 1280 --h 800`, also `--dark` if it has a dark mode. For clicks and forms use a browser tool or the project's own Playwright |
| CLI | one real command and its real output | run it, save the output, print it with `parts.terminal`. Shorten only with a visible `…` |
| Mobile | two or three key screens | simulator or emulator screenshot tool, then `parts` phone frame. Flutter and React Native often also run on web |
| Library | the smallest useful example and its result | run the example, show code as text and the result as text or picture |
| API | one request and its response | `curl` against the local server |
| Model or data | real inputs next to real outputs, including a weak one | the project's own inference or loading script |
| Game or 3D | a frame from real play, or the scene | a real frame at a good moment, a short GIF under 5 MB if motion is the point |
| Hardware | the pinout or wiring from the design files, and a photo | the user supplies the photo |
| Infra | the real resource graph or plan | parse the config files, draw with `parts.flow`. Never apply changes |

## Play it, do not only open it

One screen is an opening. Write a short browser script that does the main job from start to end, and take a picture at each step: open, first action, the central moment, the result. Number the lines under the pictures and they explain the use better than a list. Leave out what gives the ending away in a game, and anything private.

Then test the install commands of the README in a fresh clone, with a new environment.

## A good screenshot

- Shows the main job half done or done, never an empty state, a login form or an error.
- Uses invented but believable sample data. No real names, emails, faces, tokens or customer data. Look at the pixels, not only the code.
- Taken at 2x, cropped to what matters, readable at 860 px wide.
- PNG for interfaces, JPEG for photos. Under 1 MB each. Run it through an optimiser if one is installed.
- Has alt text that says what the reader would learn from it.

## Numbers

Benchmarks, sizes and accuracy: measure them, or cite where they were measured. Give the machine, the version and the date. If you did not measure it and cannot cite it, leave it out.

## If it does not run

Say so to the user with the error. Then choose, in this order: a screenshot they have, a run on sample input of one part that works, or a drawing of the real structure from the code. Never a mock-up that looks like a screenshot.
