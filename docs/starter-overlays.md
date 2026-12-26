# Starter overlays

The ready-made overlays in Simposter's **Overlays → Starter overlays** window. Simposter reads them from this repository when that window opens (at most every 10 minutes, keeping the last good copy), so a new or updated starter only needs a push here, not a Simposter release.

## Where they live

```
starter_overlays/
  index.json                         written automatically after every merge
  <name>.json                        Simposter's own starters
  images/<name>/<file>               their images
  user_submitted/
    <github-account>/<overlay>/      one overlay someone shared:
      overlay.json
      preview.jpg
      images/<file>
      fonts/<file>
previews/overlays/starter-<name>.jpg pictures of Simposter's own starters
```

Simposter's own starters stay at the top of `starter_overlays/`, with their images in `images/`: Simposter v2.1.4 and older only read that folder, and starters people already added link to those images.

Submitted overlays are each in their own folder, named after the GitHub account that sent them. Simposter v2.1.5 and newer shows them in a **Community** group with the author's name. See [CONTRIBUTING.md](../CONTRIBUTING.md) for how to send one.

## index.json

```json
{"version": 1,
 "files": ["critic-stamp.json", "..."],
 "user_submitted": [{"path": "user_submitted/alice/corner-badge/overlay.json", "author": "alice"}]}
```

`scripts/check_starters.py --index` writes it after every merge to `main` (the **Starter overlays** workflow), so nobody edits it by hand.

## A starter file

Each file holds `{"version": 1, "overlays": [...]}`. Every overlay has:

| Key | What it is |
|-----|-----------|
| `id` | `starter-` and a lower-case name with dashes, the same across updates (that's how Simposter knows it's the same overlay). A submitted one starts with `starter-<github-account>-`. |
| `name` | what the Starter overlays window shows |
| `description` | one sentence on where it sits and what it shows, 200 characters at most |
| `notes` | a line on what it needs, 160 characters at most |
| `group` | `ratings`, `informative`, `awards`, `network`, `spoilers`, `third_party` (needs another app, like Maintainerr) or `other` |
| `shape` | `card` for title cards, `thumb` for thumb art; left out for posters |
| `credit` | `{"author": "...", "url": "https://..."}` |
| `min_version` | the oldest Simposter it works on, like `v2.1.5`; older versions list it but can't add it |
| `preview` | the picture's path in this repository: 400×600 for posters, 800×450 for title cards and thumb art |
| `conditions`, `fonts`, `elements` | the whole-overlay rules, the fonts it needs (`file`, `url`) and the layers, as Simposter saves them |

Image layers use a `url` to the image, never an image file inside the JSON. Simposter's own images also carry `builtin_image`, the copy shipped inside Simposter, with the `url` as a fallback. When a user presses **Add**, Simposter downloads the images into their image library; a newer version shows as **Update available**.

## Simposter's own starters

| File | Needs | What it is |
|------|-------|-----------|
| `critic-stamp.json`, `spec-strip.json`, `award-banner.json`, `library-flags.json` | v2.1.1 | text layers only |
| `info_pills.json` | v2.1.1 | ratings and info pills, icons in `images/info-pack/` |
| `awards-season-*.json` | v2.1.1 | "Up for 13 Oscars" before a ceremony, then wins (gold) and nominations (silver), icons in `images/awards/` |
| `streaming-network-logos.json` | v2.1.1 | where the title streams and its TV network, side by side |
| `episode-*.json`, `language-pills.json`, `watched-tick.json` | v2.1.1 | title card values, icons in `images/episode/` |
| `episode-flags.json` | v2.1.2 | NEW EPISODE and premiere or finale flags in a stack |
| `jmxd.json` | | images and a font from [jmxd/Kometa](https://github.com/jmxd/Kometa), pinned to a commit |

Other creators' images and fonts are downloaded from the creator's own repository when a user adds the overlay; they aren't stored here and aren't covered by this repository's license.

## Checks

`scripts/check_starters.py` runs on every pull request. It checks every starter (ids, lengths, groups, previews, that linked files exist and are readable pictures or fonts) and, for a submission, that the pull request only adds or changes files in its author's own folder. The check always runs from `main`'s copy of the script, so a pull request can't change its own rules. Run it yourself with `python scripts/check_starters.py`.
