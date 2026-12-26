# Submitting a starter overlay

Starter overlays are the ready-made overlays in Simposter's **Overlays → Starter overlays** window. Anyone can offer one: make it in Simposter, then send it here as a pull request. pj reviews it, and once it's merged everyone sees it after pressing **Check for new**.

## From Simposter (the easy way)

1. Build your overlay on Simposter's Overlays page and check it on a few posters.
2. On its card, open the **…** menu and pick **Submit to simposter-assets**.
3. Write a short description, a note if it needs something (like Maintainerr or an MDBList key), pick a group and add your name for the credit.
4. Press **Download the package** and unzip it.
5. Press **Open GitHub's upload page** (or go to <https://github.com/PJGitHub9/simposter-assets/upload/main>), sign in, and drag the `starter_overlays` and `previews` folders onto the page. GitHub makes your own copy (a fork) of this repository for you.
6. Pick **Create a new branch for this commit and start a pull request**, then **Propose changes** and **Create pull request**.

An automatic check runs on the pull request. If it finds something to fix, it lists it on the pull request's **Checks** tab; upload the fixed file to the same branch and it runs again.

You don't need to edit `starter_overlays/index.json`: it's updated automatically after a merge.

## What a starter looks like

```
starter_overlays/<name>.json                the starter
starter_overlays/images/<name>/<file>       its images (PNG, JPG or WebP, 2 MB at most each)
starter_overlays/fonts/<name>/<file>        fonts it needs that Simposter can't download itself (TTF or OTF)
previews/overlays/starter-<name>.jpg        a picture of it (400x600 for posters, 800x450 for title cards and thumb art)
```

The JSON file holds `{"version": 1, "overlays": [...]}`. Each overlay has:

| Key | What it is |
|-----|-----------|
| `id` | `starter-` and a lower-case name with dashes, unique in this repository |
| `name` | what the Starter overlays window shows |
| `description` | one sentence on where it sits and what it shows, 200 characters at most |
| `notes` | a line on what it needs, 160 characters at most (people don't read long ones) |
| `group` | `ratings`, `informative`, `awards`, `network`, `spoilers`, `third_party` (needs another app) or `other` |
| `shape` | `card` for title cards, `thumb` for thumb art; leave it out for posters |
| `credit` | `{"author": "you", "url": "https://..."}` |
| `min_version` | the oldest Simposter it works on, like `v2.1.1` |
| `preview` | `previews/overlays/<id>.jpg` |
| `elements` | the layers, as Simposter saves them; images as `url` links to their place in this repository |

## Rules

- Only send images and fonts you made, or that you're allowed to share. Name where they came from in the credit or the note.
- No logos or artwork from other people's posters without permission.
- Keep the note short; the docs can say the rest.

The check is `scripts/check_starters.py`; run `python scripts/check_starters.py` to try it yourself.
