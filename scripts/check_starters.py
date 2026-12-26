"""Checks the starter overlays in starter_overlays/ (run on every pull request).

  python scripts/check_starters.py            check every starter
  python scripts/check_starters.py --index    also rewrite starter_overlays/index.json

Prints what's wrong, one line each, and exits 1 if anything is.
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STARTERS = ROOT / "starter_overlays"
RAW = "https://raw.githubusercontent.com/PJGitHub9/simposter-assets/main/"
GROUPS = {"ratings", "informative", "awards", "network", "spoilers", "third_party", "other"}
SHAPES = {"card", "thumb"}
MAX_DESCRIPTION, MAX_NOTES = 200, 160
MAX_IMAGE, MAX_FONT, MAX_PREVIEW = 2 * 1024 * 1024, 10 * 1024 * 1024, 1024 * 1024
IMAGE_EXT, FONT_EXT = {".png", ".jpg", ".jpeg", ".webp"}, {".ttf", ".otf"}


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


def check_file(path, rel, size_limit, exts, problems, what):
    p = ROOT / rel
    if not p.is_file():
        problems.append(f"{path.name}: {what} {rel} isn't in the repository (add it to the pull request)")
        return
    if p.suffix.lower() not in exts:
        problems.append(f"{path.name}: {what} {rel} must be {' or '.join(sorted(exts))}")
    if p.stat().st_size > size_limit:
        problems.append(f"{path.name}: {what} {rel} is larger than {size_limit // (1024 * 1024)} MB")
    if exts == IMAGE_EXT:
        try:
            from PIL import Image
            Image.open(p).verify()
        except ImportError:
            pass
        except Exception:
            problems.append(f"{path.name}: {what} {rel} isn't a readable picture")


def main() -> int:
    problems = []
    ids = {}
    files = []
    for path in sorted(STARTERS.glob("*.json")):
        if path.name == "index.json":
            continue
        files.append(path.name)
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            problems.append(f"{path.name}: not valid JSON ({e})")
            continue
        if doc.get("version") != 1 or not isinstance(doc.get("overlays"), list) or not doc["overlays"]:
            problems.append(f'{path.name}: needs "version": 1 and a non-empty "overlays" list')
            continue
        for o in doc["overlays"]:
            sid = str(o.get("id") or "")
            label = f"{path.name} ({sid or 'no id'})"
            if not re.fullmatch(r"starter-[a-z0-9][a-z0-9-]*", sid):
                problems.append(f"{label}: id must look like starter-my-overlay (lower case, digits, dashes)")
            elif sid in ids:
                problems.append(f"{label}: id {sid} is already used in {ids[sid]}")
            else:
                ids[sid] = path.name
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
                problems.append(f"{label}: min_version must look like v2.1.1 or v2.1.1-beta.18")
            if not str((o.get("credit") or {}).get("author") or "").strip():
                problems.append(f"{label}: needs credit.author")
            if not isinstance(o.get("elements"), list) or not o["elements"]:
                problems.append(f"{label}: needs at least one layer in elements")
            preview = str(o.get("preview") or "")
            if not preview:
                problems.append(f"{label}: needs a preview picture (previews/overlays/{sid}.jpg)")
            else:
                check_file(path, preview, MAX_PREVIEW, IMAGE_EXT, problems, "preview")
            for url in urls_in(o.get("elements") or []):
                if url.startswith(RAW):
                    check_file(path, url[len(RAW):], MAX_IMAGE, IMAGE_EXT, problems, "image")
                elif not url.startswith("https://"):
                    problems.append(f"{label}: image link {url} must start with https://")
            for font in o.get("fonts") or []:
                url = str((font or {}).get("url") or "")
                if url.startswith(RAW):
                    check_file(path, url[len(RAW):], MAX_FONT, FONT_EXT, problems, "font")
                elif url and not url.startswith("https://"):
                    problems.append(f"{label}: font link {url} must start with https://")
    if "--index" in sys.argv:
        (STARTERS / "index.json").write_text(json.dumps({"version": 1, "files": files}, indent=1) + "\n", encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    lines = ([f"### {len(problems)} thing(s) to fix", ""] + [f"- {p}" for p in problems]) if problems else \
        [f"### All {len(ids)} starter overlays look good"]
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
