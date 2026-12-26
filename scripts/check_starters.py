"""Checks the starter overlays (run on every pull request) and writes index.json.

  python scripts/check_starters.py                 check every starter
  python scripts/check_starters.py --index         also rewrite starter_overlays/index.json
  python scripts/check_starters.py --root DIR      check the files in DIR (default: this repository)

Two kinds of starter live here:

  starter_overlays/<name>.json                                  Simposter's own
  starter_overlays/user_submitted/<github-name>/<overlay>/      submitted by someone:
      overlay.json, preview.jpg, images/<file>, fonts/<file>

On a pull request, set PR_AUTHOR (the GitHub account that opened it) and
CHANGED_FILES (a file listing every path the pull request adds, changes or
removes, one a line). Someone who isn't a maintainer may only change files in
starter_overlays/user_submitted/<their account>/.

Prints what's wrong, one line each, and exits 1 if anything is.
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if "--root" in sys.argv:
    ROOT = Path(sys.argv[sys.argv.index("--root") + 1]).resolve()
STARTERS = ROOT / "starter_overlays"
USER_DIR = "starter_overlays/user_submitted"
RAW = "https://raw.githubusercontent.com/PJGitHub9/simposter-assets/main/"
MAINTAINERS = {"pjgithub9", "github-actions[bot]", "dependabot[bot]"}
GROUPS = {"ratings", "informative", "awards", "network", "spoilers", "third_party", "other"}
SHAPES = {"card", "thumb"}
MAX_DESCRIPTION, MAX_NOTES = 200, 160
MAX_IMAGE, MAX_FONT, MAX_PREVIEW = 2 * 1024 * 1024, 10 * 1024 * 1024, 1024 * 1024
IMAGE_EXT, FONT_EXT = {".png", ".jpg", ".jpeg", ".webp"}, {".ttf", ".otf"}
NAME = r"[a-z0-9](?:[a-z0-9]|-(?=[a-z0-9])){0,38}"   # a GitHub account, lower case
SLUG = r"[a-z0-9][a-z0-9-]{0,59}"
USER_FILE = re.compile(rf"^{USER_DIR}/({NAME})/({SLUG})/overlay\.json$")
USER_ANY = re.compile(rf"^{USER_DIR}/([^/]+)/([^/]+)/(.+)$")


def urls_in(node):
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, str) and k in ("url",):
                yield v
            elif k == "badge_urls" and isinstance(v, dict):
                yield from (u for u in v.values() if isinstance(u, str))
            else:
                yield from urls_in(v)
    elif isinstance(node, list):
        for v in node:
            yield from urls_in(v)


def check_file(label, rel, size_limit, exts, problems, what, inside=None):
    """A file the starter links to: in the repository, the right kind, small enough,
    and (for a submitted starter) inside its own folder."""
    if inside and not rel.startswith(inside + "/"):
        problems.append(f"{label}: {what} {rel} must be inside {inside}/")
        return
    p = ROOT / rel
    if ".." in rel.split("/") or not p.is_file():
        problems.append(f"{label}: {what} {rel} isn't in the repository (add it to the pull request)")
        return
    if p.suffix.lower() not in exts:
        problems.append(f"{label}: {what} {rel} must be {' or '.join(sorted(exts))}")
    if p.stat().st_size > size_limit:
        problems.append(f"{label}: {what} {rel} is larger than {size_limit // (1024 * 1024)} MB")
    if exts == IMAGE_EXT:
        try:
            from PIL import Image
            Image.open(p).verify()
        except ImportError:
            pass
        except Exception:
            problems.append(f"{label}: {what} {rel} isn't a readable picture")


def check_overlays(rel, doc, ids, problems, owner=None, folder=None):
    """Every overlay in one starter file. owner/folder: a submitted starter's
    GitHub account and folder, which its id, preview and files must match."""
    for o in doc["overlays"]:
        sid = str(o.get("id") or "")
        label = f"{rel} ({sid or 'no id'})"
        if not re.fullmatch(r"starter-[a-z0-9][a-z0-9-]*", sid):
            problems.append(f"{label}: id must look like starter-my-overlay (lower case, digits, dashes)")
        elif owner and not sid.startswith(f"starter-{owner}-"):
            problems.append(f"{label}: id must start with starter-{owner}- (your GitHub account)")
        elif sid in ids:
            problems.append(f"{label}: id {sid} is already used in {ids[sid]}")
        else:
            ids[sid] = rel
        if not str(o.get("name") or "").strip():
            problems.append(f"{label}: needs a name")
        desc, notes = str(o.get("description") or ""), str(o.get("notes") or "")
        if not desc.strip():
            problems.append(f"{label}: needs a description")
        if len(desc) > MAX_DESCRIPTION:
            problems.append(f"{label}: description is {len(desc)} characters; keep it to {MAX_DESCRIPTION}")
        if len(notes) > MAX_NOTES:
            problems.append(f"{label}: note is {len(notes)} characters; keep it to {MAX_NOTES} (people don't read long ones)")
        if o.get("group") not in GROUPS:
            problems.append(f"{label}: group must be one of {', '.join(sorted(GROUPS))}")
        if "shape" in o and o["shape"] not in SHAPES:
            problems.append(f'{label}: shape must be "card" (title cards) or "thumb" (thumb art); leave it out for posters')
        if o.get("min_version") and not re.fullmatch(r"v\d+\.\d+\.\d+(-beta\.\d+)?", str(o["min_version"])):
            problems.append(f"{label}: min_version must look like v2.1.5")
        if not str((o.get("credit") or {}).get("author") or "").strip():
            problems.append(f"{label}: needs credit.author")
        if not isinstance(o.get("elements"), list) or not o["elements"]:
            problems.append(f"{label}: needs at least one layer in elements")
        preview = str(o.get("preview") or "")
        if not preview:
            where = f"{folder}/preview.jpg" if folder else f"previews/overlays/{sid}.jpg"
            problems.append(f"{label}: needs a preview picture ({where})")
        else:
            check_file(label, preview, MAX_PREVIEW, IMAGE_EXT, problems, "preview", folder)
        for url in urls_in(o.get("elements") or []):
            if url.startswith(RAW):
                check_file(label, url[len(RAW):], MAX_IMAGE, IMAGE_EXT, problems, "image", folder)
            elif not url.startswith("https://"):
                problems.append(f"{label}: image link {url} must start with https://")
        for font in o.get("fonts") or []:
            url = str((font or {}).get("url") or "")
            if url.startswith(RAW):
                check_file(label, url[len(RAW):], MAX_FONT, FONT_EXT, problems, "font", folder)
            elif url and not url.startswith("https://"):
                problems.append(f"{label}: font link {url} must start with https://")


def load(path, rel, problems):
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        problems.append(f"{rel}: not valid JSON ({e})")
        return None
    if doc.get("version") != 1 or not isinstance(doc.get("overlays"), list) or not doc["overlays"]:
        problems.append(f'{rel}: needs "version": 1 and a non-empty "overlays" list')
        return None
    return doc


def check_pull_request(problems):
    """Someone who isn't a maintainer only changes their own folder."""
    author = os.environ.get("PR_AUTHOR", "").strip().lower()
    listing = os.environ.get("CHANGED_FILES", "")
    if not author or not listing or author in MAINTAINERS:
        return
    own = f"{USER_DIR}/{author}/"
    changed = [line.strip() for line in Path(listing).read_text(encoding="utf-8").splitlines() if line.strip()]
    outside = [f for f in changed if not f.startswith(own)]
    for f in outside[:20]:
        problems.append(f"{f}: a submission can only add or change files in {own} (the folder named after your GitHub account)")
    if len(outside) > 20:
        problems.append(f"... and {len(outside) - 20} more files outside {own}")


def main() -> int:
    problems = []
    ids = {}
    files = []
    submitted = []
    # Simposter's own starters.
    for path in sorted(STARTERS.glob("*.json")):
        if path.name == "index.json":
            continue
        files.append(path.name)
        doc = load(path, path.name, problems)
        if doc:
            check_overlays(path.name, doc, ids, problems)
    # Submitted starters: one folder each, starter_overlays/user_submitted/<account>/<overlay>/.
    user_root = ROOT / USER_DIR
    if user_root.is_dir():
        for path in sorted(user_root.rglob("*")):
            if not path.is_file() or path.parent == user_root:
                continue  # the folder's own README
            rel = path.relative_to(ROOT).as_posix()
            m = USER_ANY.match(rel)
            if not m or not re.fullmatch(NAME, m.group(1)) or not re.fullmatch(SLUG, m.group(2)):
                problems.append(f"{rel}: submitted files go in {USER_DIR}/<your-github-account>/<overlay-name>/ "
                                "(lower case letters, digits and dashes)")
                continue
            if path.suffix.lower() == ".json" and not USER_FILE.match(rel):
                problems.append(f"{rel}: the starter's file is called overlay.json, one per folder")
        for path in sorted(user_root.glob("*/*/overlay.json")):
            rel = path.relative_to(ROOT).as_posix()
            m = USER_FILE.match(rel)
            if not m:
                continue
            doc = load(path, rel, problems)
            if doc:
                folder = f"{USER_DIR}/{m.group(1)}/{m.group(2)}"
                check_overlays(rel, doc, ids, problems, owner=m.group(1), folder=folder)
                submitted.append({"path": rel[len("starter_overlays/"):], "author": m.group(1)})
    check_pull_request(problems)

    if "--index" in sys.argv:
        # "files" is what every Simposter reads; "user_submitted" is read from v2.1.5.
        index = {"version": 1, "files": files, "user_submitted": submitted}
        (STARTERS / "index.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    lines = ([f"### {len(problems)} thing(s) to fix", ""] + [f"- {p}" for p in problems]) if problems else \
        [f"### All {len(ids)} starter overlays look good ({len(submitted)} submitted)"]
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
