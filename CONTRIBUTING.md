# Sharing a starter overlay

Starter overlays are the ready-made overlays in Simposter's **Overlays → Starter overlays** window. Anyone can share one: make it in Simposter, then send it here as a pull request. pj reviews it, and once it's merged everyone sees it in the **Community** group after pressing **Check for new** (Simposter v2.1.5 or newer).

## From Simposter (the easy way)

This needs Simposter v2.1.5 or newer, which builds the package for your own folder (an older Simposter's package won't pass the check).

1. Build your overlay on Simposter's Overlays page and check it on a few of your titles.
2. On its card, open the **…** menu and pick **Submit to simposter-assets**.
3. Write a short description, a note if it needs something (like Maintainerr or an MDBList key), pick a group and type your **GitHub account** name. Pick one of your titles for the picture, or upload one.
4. Press **Download the package** and unzip it.
5. Press **Open GitHub's upload page** (or go to <https://github.com/PJGitHub9/simposter-assets/upload/main>), sign in with that GitHub account, and drag the `starter_overlays` folder onto the page. GitHub makes your own copy (a fork) of this repository for you.
6. Pick **Create a new branch for this commit and start a pull request**, then **Propose changes**, fill in the short checklist and press **Create pull request**.

An automatic check runs on the pull request. If it finds something to fix, it lists it on the pull request's **Checks** tab; upload the fixed file to the same branch and it runs again.

To update your overlay later, submit it again with the same name: the package goes to the same folder.

## Your folder

Everything for one overlay goes in one folder, named after your GitHub account (lower case) and the overlay:

```
starter_overlays/user_submitted/<your-github-account>/<overlay-name>/
  overlay.json      the overlay
  preview.jpg       a picture of it (400x600 for posters, 800x450 for title cards and thumb art)
  images/<file>     its images (PNG, JPG or WebP, 2 MB at most each)
  fonts/<file>      fonts it needs that Simposter can't download itself (TTF or OTF)
```

A pull request from you can only add or change files in `starter_overlays/user_submitted/<your-github-account>/`; the check stops anything else. Its id starts with `starter-<your-github-account>-`, and its images and fonts link to files in its own folder (or to another `https://` address). You don't need to edit `starter_overlays/index.json`: it's updated automatically after a merge. [docs/starter-overlays.md](docs/starter-overlays.md) describes every key in `overlay.json`.

## Rules

- Only send images and fonts you made, or that their creator lets anyone share. Name where they came from in the credit or the note.
- No logos or artwork from other people's posters without permission.
- Keep the note short; people don't read long ones.
- Offensive or misleading overlays aren't merged.

Run the check yourself with `python scripts/check_starters.py` (it needs Pillow to check pictures).

## Other changes

Fixes to Simposter's own starters, presets, fonts or scripts are welcome too: open a pull request and say what it changes. Problems with Simposter itself go to the [Simposter repository](https://github.com/PJGitHub9/Simposter/issues).
