# Default presets

`presets/defaults.json` holds the starter presets Simposter imports during first-run setup and from **Template Manager → Import Simposter defaults**. Simposter reads it at most every 10 minutes (the last good copy is kept on the user's server, and Simposter's own bundled presets are used when it can't be reached), so a new or improved default only needs a push here.

- Shape: `{"version": 1, "fonts": [...], "templates": {"uniformlogo": {"presets": [...]}, "kometa": {"presets": [...]}}}`.
- Each preset has a `name` (its id is made from the name, or set `id`), `options`, and optionally `season_options` (only the settings that differ from `options`).
- Optional `min_version` (e.g. `"v1.8.40"`) on a preset that uses an option older Simposter versions don't have. Older installs keep their bundled preset of the same name instead, or skip it.
- `fonts`: extra font names to download when the presets are imported (the fonts in `fonts/` are downloaded anyway).
- Importing again overwrites presets with the same name, so users get an updated default by importing again. A preset the user renamed or saved under a new name isn't touched.

Easiest way to make or change one: build it in Simposter's editor, save it, then **Template Manager → Export** and copy its `options`/`season_options` into this file.
