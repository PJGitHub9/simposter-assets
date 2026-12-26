# Logos

`logos/` holds studio, network and streaming logos (PNG), and `logos.json` lists them: `{"name", "url", "date_added"}` and, where one was found, the TMDb company id. Simposter v2.1.6 and older read `logos.json` for studio badges (and v2.1.5 and older for network and streaming logos). From v2.1.7 Simposter uses TMDb's own logos and doesn't read this folder.

They come from [lynxstrike/lynxstrike.repo](https://github.com/lynxstrike/lynxstrike.repo). The **Sync Missing Logos** workflow (`.github/workflows/check_missing.yml`) copies new and changed ones every Monday, updates `logos.json` with `scripts/logos/generate_asset_index.py`, looks up TMDb ids for new ones with `scripts/logos/enrich_tmdb_ids.py` and makes a release.

Run either script from the repository root, for example `python3 scripts/logos/generate_asset_index.py`. `enrich_tmdb_ids.py` needs `TMDB_API_KEY` in the environment or a `.env` file.
