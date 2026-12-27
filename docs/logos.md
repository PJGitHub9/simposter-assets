# Logos

`logos/` holds studio, network and streaming logos (PNG), and `logos.json` lists them: `{"name", "url", "date_added"}` and, where one was found, the TMDb company id. Simposter reads `logos.json` for studio, network and streaming badges and for network and streaming logo layers (v2.1.6 and v2.1.7 used TMDb's logos instead; v2.1.8 is back to this set).

They come from [lynxstrike/lynxstrike.repo](https://github.com/lynxstrike/lynxstrike.repo)'s "Studio Icons - Coloured - Modded" pack, based on Kodi's studio icons and licensed CC BY-SA 3.0 US: credit the pack, and share edited versions under the same licence. [logos/LICENSE.txt](../logos/LICENSE.txt) has the details. The **Sync Missing Logos** workflow (`.github/workflows/check_missing.yml`) copies new and changed ones every Monday, updates `logos.json` with `scripts/logos/generate_asset_index.py`, looks up TMDb ids for new ones with `scripts/logos/enrich_tmdb_ids.py` and makes a release.

Run either script from the repository root, for example `python3 scripts/logos/generate_asset_index.py`. `enrich_tmdb_ids.py` needs `TMDB_API_KEY` in the environment or a `.env` file.
