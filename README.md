# Trainingsgids

4-day Upper / Lower split with dumbbells and an adjustable bench, with exercise animations and instructions (in Dutch).

View it on GitHub Pages: https://timbloembergen.github.io/trainingsgids/

## How it is built

`index.html` is generated. Do not edit it by hand.

- `src/template.html`: the page text and styles, with an `{{anim:<id>}}` placeholder per exercise.
- `tools/exercises.py`: the key poses, tempo and highlighted muscles of each exercise.
- `tools/rig.py`: the figure (shapes, joints, inverse kinematics) and the SVG/CSS output.
- `media/<id>.mp4`: a rendered 3D animation that replaces the drawn one for that exercise (see `tools/blender/README.md`).

```bash
python3 tools/build.py            # writes index.html
python3 tools/build.py --debug    # also writes debug/<id>.html with still frames
tools/shoot.sh <id> ...           # renders debug/<id>.png with headless Chrome
```

The home-screen icon (`apple-touch-icon.png`, `icon-192.png`, `icon-512.png`) is drawn by `python3 tools/icon.py` (needs Pillow) from the figure in `tools/icon-figure.png`; `manifest.webmanifest` names the app.

The drawn animations are plain SVG with CSS keyframes, without JavaScript, so they also work offline and in the iOS Files preview. Rendered videos are loaded from `media/` and play only while visible. Tap an animation to pause it. With "reduce motion" turned on, animations start paused.

The guide always opens on the week page (a training or walk that still runs keeps its own page), in the Neon look; Instellingen > Weergave can switch to Auto (follow the phone), Licht or Donker. Neon is near-black with pink and mint; its rules are in `src/neon.css`.

## Wandelen (walks)

The Wandelen tab makes random round walks of a chosen length and follows them with GPS.

- `src/walk.js` holds the code; `tools/build.py` puts it into `index.html`.
- Routes come from [openrouteservice](https://openrouteservice.org) at `api.heigit.org/openrouteservice/v2` (`api.openrouteservice.org` is gone since 2026-11-24); address search uses its Pelias geocoder at `api.heigit.org/pelias/v1/search`, with the same key in the `Authorization` header (`round_trip` on the `foot-walking` or `foot-hiking` profile, with a green/quiet preference). Each person needs their own free key from account.heigit.org, entered in the tab and stored only in the browser. The free key allows 40 route requests a minute and 2000 a day, for everyone who uses it, so the app is frugal: it learns how much longer routes come out than asked (per kind, and for playground loops; `stretch` in the walk prefs) and asks for that length straight away, asks once more at most per route (when it is not within ±10%, at least ±300 m, or walks back over itself), and shows fewer routes rather than searching again when two look alike. Three routes cost 3 to 6 requests. Under the API-key the settings show how many this phone sent today.
- **Langs een speeltuin** (switch under Soort route): the app asks Overpass (overpass.openstreetmap.fr, else overpass-api.de; a busy server once more after 2 s) for public `leisure=playground` within reach, with Nominatim (`[playground]`, at most 40) as the last resort; no Russian servers, and no key, picks up to three in different directions at about L/4.5 from the start, and plans each loop as start → playground → turning point → start (not a round_trip), with the turning point placed so the loop is about the chosen length. The playground shows as an orange dot, on the route card, and as a spoken "Je bent bij de speeltuin". When none fits, it makes ordinary routes and says so.
- The distance is set in kilometres or in steps. Steps become metres with your step length (Instellingen › Wandelen, default 75 cm); steps walked are the GPS distance divided by it, an estimate.
- The map is [Leaflet](https://leafletjs.com) 1.9.4 in `vendor/` (loaded only when the tab opens) with OpenStreetMap tiles.
- While following: position, walked and remaining distance, the next turn (spoken in Dutch if turned on), a warning more than 40 m off the route, and the screen kept on. A running walk is saved every 10 seconds, so it resumes when iOS closes the app. A web app cannot follow you with the screen off.
- The key, spoken directions and step length are set on the Instellingen page (card Wandelen); the key shows as dots until you tap Toon. Without a key the Wandelen tab shows a card with a button to that form.
- Saved routes, walks (with GPX export) and preferences stay in localStorage (`tg:walk-favs`, `tg:walks`, `tg:walk-prefs`). Walks also go to the Google Sheet (see below).
- Apple Health: a web app cannot write to it, so on iPhone/iPad the end of a walk runs the Opdrachten shortcut "Wandeling loggen" (like "Training loggen" for a training) with JSON text: `duur` (minutes), `geleden` (minutes since the start), `kcal` (walking MET for the pace × last weighing, else 80 kg), `km` and `naam`. The shortcut logs a walking workout. It runs straight away when "Automatisch opslaan na een training of wandeling" is on (Instellingen, Apple Gezondheid & Fitness), which also explains how to make the shortcut; otherwise, or when iOS does not open it, the button after the walk does.

## Logbook and Google Sheet

The guide keeps a per-set logbook in the browser (localStorage). The logbook is leading: it is written into the Week columns of the training tab in Google Sheets, which is the only copy outside the browser.

**Exercises:** the guide is leading. Every sync sends its plan (the exercises per day in the order of the sheet's # column, with name, muscles, bench, sets x reps and rest); the script keeps that order and writes those five cells next to the # of each row. Changing or replacing an exercise in the guide therefore needs no new version of the script, and text typed into those five cells is overwritten by the next sync.

**Weeks:** each training goes to the Week column of its calendar week (Monday to Sunday). A training done up to 3 days after its planned day that already falls in the next week (Sunday's Day 4 on Monday) still counts for the previous week, as long as that week has no training of the exercise yet. Per exercise and week the latest training wins.

**Walks:** every sync also sends the walks from the Wandelen tab, and a finished walk starts a sync. The script writes them to the tab "Wandelingen" (created when needed), one row per walk: date, start time, schedule week, km, estimated steps, duration, pace, planned km, name and kind. The track goes along once and is kept in a hidden column, so "Herstel uit sheet" brings walks back too.

**Steps:** an iPhone automation runs a shortcut that posts `{ action: "steps", token, date, steps }` to the web app; health data can only be read while the phone is unlocked, so start it from opening an app, not at a time in the night. With both an Apple Watch and an iPhone it posts `watch` and `phone` instead of `steps`: two Find Health Samples actions (one per source, grouped by hour), each sent as `Start Date|Value`. The script takes the highest of the two per hour, so steps are not counted twice and count on when the watch is off. The script keeps the steps per day (the last 400 days) in its properties, writes them to the tab "Stappen" (one row per week, Monday to Sunday, with the average) and the week's average to the weight tab. The guide shows them on Week and Voortgang after a sync.

**Settings backup:** each sync also sends the guide's settings (`tg:ors-key`, `tg:walk-prefs` without the last start point, `tg:walk-favs`, `tg:theme`, `tg:health-auto`, `tg:wake`) when they changed since the sheet last got them. The script keeps them in its script properties (split in pieces of 2500 characters, at most 400 000), not in a tab, and "Herstel uit sheet" gives them back. A device only replaces the backup once it made the first one or restored it (`tg:settings-sync`), so a new, empty install cannot wipe it; on a device that already has the backup, a restore leaves its settings alone.

**Koppelcode:** Instellingen › Google Sheet › "Koppelcode kopiëren" copies the guide's address with `#koppel=` and the web app link and code (base64url). Opened as a link, or pasted in the Koppelcode field of Sync instellen, it sets up the sync and offers the restore when the logbook is empty. On iOS a link opens in Safari, not in the home-screen app, so paste it there. It holds the code, so keep it like a password.

**Script updates:** `Code.gs` has a `SCRIPT_VERSION`; raise it with every change (`tools/build.py` warns when `Code.gs` changed since main without it). The guide is built with that number, and while a sync answers with an older version, Instellingen shows the steps to update the script in the sheet, with a button that sends them (share sheet, else the clipboard) to a computer, because the script editor is no good on a phone: open `Code.gs` on raw.githubusercontent.com, paste it in the script editor (and `appsscript.json` for a script older than version 4), then Deploy > Manage deployments > edit > New version (the web app URL stays the same). The script does not update itself: calling the Apps Script API from the script needs a standard Google Cloud project.

**Sync:** `tools/apps-script/Code.gs` runs as an Apps Script web app inside the Google Sheet. Run `setup()` once to create the code, deploy it as a web app (execute as me, access anyone) and enter the URL and code in the guide under Instellingen > Sync instellen. The guide then syncs when an exercise is finished, when it is opened or comes back to the foreground more than 1 minute after the last sync (for the steps), or with the Sync button. The URL and code are stored only in the browser, never in this repo.
