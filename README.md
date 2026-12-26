# simposter-assets

This repository contains studio logos used by [Simposter](https://github.com/PJGitHub9/Simposter/).

Thanks to [lynxstrike](https://github.com/lynxstrike) for sourcing the icons. We are not otherwise affiliated.

## Fonts

`fonts/` holds free fonts Simposter can download for poster text, so they don't depend on any other repo.

- `fonts/fonts.json` lists every font name Simposter can use (e.g. `Roboto-Medium`), the file it comes from, and, for variable fonts that hold several weights in one file, which named weight to use.
- `fonts/licenses/` has each family's license. All fonts here are under the SIL Open Font License 1.1 and come from [Google Fonts](https://github.com/google/fonts).

To add a font: put the `.ttf` in `fonts/`, its license in `fonts/licenses/`, and an entry per name in `fonts.json`. Only add fonts whose license allows redistribution (OFL or Apache 2.0); commercial fonts such as Arial or Helvetica can't go here.

## Default presets

`presets/defaults.json` holds the starter presets Simposter imports during first-run setup and from **Template Manager → Import Simposter defaults**. Simposter reads it at most every 10 minutes (the last good copy is kept on the user's server, and Simposter's own bundled presets are used when it can't be reached), so a new or improved default only needs a push here.

- Shape: `{"version": 1, "fonts": [...], "templates": {"uniformlogo": {"presets": [...]}, "kometa": {"presets": [...]}}}`.
- Each preset has a `name` (its id is made from the name, or set `id`), `options`, and optionally `season_options` (only the settings that differ from `options`).
- Optional `min_version` (e.g. `"v1.8.40"`) on a preset that uses an option older Simposter versions don't have. Older installs keep their bundled preset of the same name instead, or skip it.
- `fonts`: extra font names to download when the presets are imported (the fonts in `fonts/` are downloaded anyway).
- Importing again overwrites presets with the same name, so users get an updated default by importing again. A preset the user renamed or saved under a new name isn't touched.

Easiest way to make or change one: build it in Simposter's editor, save it, then **Template Manager → Export** and copy its `options`/`season_options` into this file.

## Starter overlays

`starter_overlays/` holds the ready-made overlays shown under **Overlays → Starter overlays** in Simposter. Simposter reads this folder when that window opens (at most every 10 minutes), so a new or updated starter only needs a push here, not a Simposter release.

- `starter_overlays/index.json` lists the files to read: `{"version": 1, "files": ["jmxd.json", ...]}`.
- Each file holds `{"version": 1, "overlays": [...]}`. Every overlay has an `id` (keep it the same across updates; that's how Simposter knows it's the same overlay), `name`, `description`, `notes`, `credit` (`author`, `url`), `conditions` (whole-overlay rules), `fonts` (`file`, `url`) and `elements` (the layers). Image layers use a `url` to the image, never an image file in this repo.
- Optional `min_version` (e.g. `"v1.8.40"`): older Simposter versions list the overlay but can't add it. Set it when a starter uses a newer overlay feature.

To add one: build it in Simposter, copy its layers into a new file here (image layers pointing at the creator's images with `url`), and add the file name to `index.json`. Users who already added a starter get the new version when they press **Replace**.

Other creators' images and fonts are not stored here and are not covered by this repository's license: they're downloaded from the creator's own repository when a user adds the overlay. Only link to files whose creator shares them publicly, and credit them in `notes` and `credit`. `jmxd.json` uses images and a font from [jmxd/Kometa](https://github.com/jmxd/Kometa), pinned to a commit.

Simposter's own starters (`critic-stamp.json`, `spec-strip.json`, `award-banner.json`, `library-flags.json`, `info_pills.json`) need Simposter v2.1.1. The first four are text layers only, with no images. `info_pills.json` uses Simposter's own icons, kept in `starter_overlays/images/info-pack/`; each image layer has `builtin_image` (the copy shipped inside Simposter) and a `url` to this repo as a fallback. Each starter's picture in the Starter overlays window is `preview`, a 400×600 JPEG in `previews/overlays/`.

The three **Awards season** starters (`awards-season-oscars.json`, `awards-season-golden-globes.json`, `awards-season-emmys.json`) need Simposter v2.1.1. They show "Up for 13 Oscars" in the 60 days before a ceremony, then how many the title won (gold, "6 Oscars") and didn't win (silver, "7 nominated"). Their icons are Simposter's own drawings, a colour and symbol per award (Oscars: a clapperboard on black, Golden Globes: a globe on deep blue, Emmys: a TV on purple), in `starter_overlays/images/awards/`.

`streaming-network-logos.json` (Simposter v2.1.1 or newer) shows where the title streams and its TV network as two logos side by side at the bottom center, from this repo's `logos/` folder.

Anyone can submit a starter overlay: see [CONTRIBUTING.md](CONTRIBUTING.md). In Simposter it's **Submit to simposter-assets** in an overlay's … menu.

Each starter names its group in the Starter overlays window with `"group"`: `ratings`, `informative`, `awards`, `network` (networks and streaming), `spoilers` or `third_party` (needs another app, like Maintainerr).

Title card and thumb art starters set `"shape": "card"` or `"thumb"` (posters leave it out), and need Simposter v2.1.1 for the episode values (`episode_rating`, `days_since_air`, `episode_flag`). Their icons are in `starter_overlays/images/episode/`. `episode-flags.json` needs Simposter v2.1.2: its flags sit in a stack (`queue_stack`: a corner, a direction and a gap), so NEW EPISODE comes first and a premiere or finale flag follows it, or takes its place when the episode isn't new.

## Awards data

`awards/` holds what Simposter's awards season overlays need from Wikidata.

- `awards/index.json` lists the award sets, and each set (`oscars.json`, `golden_globes.json`, `emmys.json`) names the award's Wikidata item and how many years back to look. Simposter reads these at most every 10 minutes, so an award can be fixed or added here without a release.
- `awards/data/<id>.json` is the day's nominations and wins for each award, built from Wikidata by `scripts/build_awards.py`. The **Awards data** workflow (`.github/workflows/awards.yml`) runs it every day at 07:17 UTC, when an award set changes, or by hand from the Actions tab. Simposter downloads this file once a day in about a second, instead of running a Wikidata query that can take a minute. It asks Wikidata itself only when the file is missing, names another Wikidata item or is more than 45 days old.
- A file is only committed when its nominations change, or when it's 30 days old. That keeps the repo active, so GitHub doesn't pause the daily schedule (it pauses scheduled workflows after 60 days with no activity). If the schedule ever stops, Simposter falls back to Wikidata after 45 days, and **Run workflow** in the Actions tab starts it again.
- Wikidata lists only some nominations for the Golden Globes and Emmys (often just the wins), so their sets also name their ceremony pages on English Wikipedia (`"wikipedia": ["{ordinal} Golden Globe Awards"]`; for the Emmys also the Creative Arts page). The job reads each page's winners and nominees tables, where the winner is the bold entry, and finds each nominated show or film on Wikidata through the article the page links to, so titles are matched by their TMDb and IMDb IDs, never by name. A page replaces Wikidata's entries for that ceremony; the next ceremony's page is read as soon as its nominations are out. The job installs beautifulsoup4 to read the pages.
- The data comes from Wikidata, which is CC0 (public domain), and for the Golden Globes and Emmys from English Wikipedia's ceremony pages.
