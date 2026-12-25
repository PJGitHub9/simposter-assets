#!/usr/bin/env python3
"""Build awards/data/<id>.json from Wikidata, once a day (GitHub Actions:
.github/workflows/awards.yml), so each Simposter downloads a ready file in
about a second instead of running a Wikidata query that can take a minute.

For each award set in awards/index.json (Oscars, Emmys, Golden Globes...),
one SPARQL query lists every nomination (P1411) and win (P166) in the award's
categories at ceremonies of the set's last N years, on the title or on a
person "for work" (P1686) the title. It's the same query Simposter runs
itself when this file is missing or old (backend/awards_season.py).

The file is only rewritten when the nominations change, or when it's 30
days old (so the repo has activity and GitHub keeps the daily schedule on;
Simposter treats a file older than 45 days as stale and asks Wikidata).

Python standard library only. Usage: python3 scripts/build_awards.py [id ...]
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AWARDS = ROOT / "awards"
DATA = AWARDS / "data"
WIKIDATA_URL = "https://query.wikidata.org/sparql"
USER_AGENT = "simposter-assets awards builder (https://github.com/PJGitHub9/simposter-assets)"
FORMAT = 1
KEEPALIVE_DAYS = 30
QID = re.compile(r"^Q\d+$")


def sparql(award_qid, since):
    # Keep in step with backend/awards_season.py sparql() in Simposter.
    return f"""SELECT ?item ?who ?cat ?catLabel ?won ?ceremony ?ceremonyLabel ?date ?tmdbm ?tmdbt ?imdb WHERE {{
  ?cat (wdt:P31|wdt:P279|wdt:P361) wd:{award_qid} .
  {{ ?item p:P1411 ?st . ?st ps:P1411 ?cat . BIND(?item AS ?who) BIND(0 AS ?won) }}
  UNION {{ ?item p:P166 ?st . ?st ps:P166 ?cat . BIND(?item AS ?who) BIND(1 AS ?won) }}
  UNION {{ ?who p:P1411 ?st . ?st ps:P1411 ?cat ; pq:P1686 ?item . BIND(0 AS ?won) }}
  UNION {{ ?who p:P166 ?st . ?st ps:P166 ?cat ; pq:P1686 ?item . BIND(1 AS ?won) }}
  ?st pq:P805 ?ceremony .
  ?ceremony wdt:P585 ?date .
  FILTER(?date >= "{since}T00:00:00Z"^^xsd:dateTime)
  OPTIONAL {{ ?item wdt:P4947 ?tmdbm }}
  OPTIONAL {{ ?item wdt:P4983 ?tmdbt }}
  OPTIONAL {{ ?item wdt:P345 ?imdb }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}}"""


def qid(uri):
    return str(uri or "").rsplit("/", 1)[-1]


def ask(query, tries=3):
    url = WIKIDATA_URL + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    req = urllib.request.Request(url, headers={"Accept": "application/sparql-results+json", "User-Agent": USER_AGENT})
    for n in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            print(f"  try {n + 1} failed: {e}", flush=True)
            if n + 1 == tries:
                raise
            time.sleep(30 * (n + 1))


def compact(answer):
    """The answer as small tables: categories, ceremonies, titles and one
    [title, person, category, ceremony, won] row per statement, sorted so the
    file only changes when the nominations do."""
    cats, cers, titles, noms = {}, {}, {}, set()
    for b in answer.get("results", {}).get("bindings", []):
        v = {k: (b.get(k) or {}).get("value") for k in
             ("item", "who", "cat", "catLabel", "won", "ceremony", "ceremonyLabel", "date", "tmdbm", "tmdbt", "imdb")}
        if not v["item"] or not v["cat"] or not v["ceremony"] or not v["date"]:
            continue
        item, cat, cer = qid(v["item"]), qid(v["cat"]), qid(v["ceremony"])
        if not (v["tmdbm"] or v["tmdbt"] or v["imdb"]) and item not in titles:
            continue  # nothing to match a library title by
        cats[cat] = v["catLabel"] or cat
        cers[cer] = [v["ceremonyLabel"] or cer, str(v["date"])[:10]]
        t = titles.setdefault(item, ["", "", ""])
        for i, k in enumerate(("tmdbm", "tmdbt", "imdb")):
            if v[k] and not t[i]:
                t[i] = v[k]
        noms.add((item, qid(v["who"] or v["item"]), cat, cer, 1 if str(v["won"]) in ("1", "true") else 0))
    return {"categories": dict(sorted(cats.items())), "ceremonies": dict(sorted(cers.items())),
            "titles": dict(sorted(titles.items())), "nominations": [list(n) for n in sorted(noms)]}


def build(aset):
    out = DATA / f"{aset['id']}.json"
    since = date(date.today().year - int(aset.get("years") or 10), 1, 1).isoformat()
    t0 = time.time()
    body = compact(ask(sparql(aset["wikidata_award"], since)))
    print(f"{aset['name']}: {len(body['nominations'])} statements for {len(body['titles'])} titles "
          f"in {time.time() - t0:.0f}s", flush=True)
    if not body["nominations"]:
        print(f"  Wikidata listed nothing for {aset['wikidata_award']}; keeping the old file", flush=True)
        return False
    old = None
    try:
        old = json.loads(out.read_text(encoding="utf-8"))
    except Exception:
        pass
    now = datetime.now(timezone.utc)
    if old and old.get("format") == FORMAT and old.get("award") == aset["wikidata_award"] \
            and old.get("since") == since and {k: old.get(k) for k in body} == body:
        try:
            written = datetime.fromisoformat(str(old["updated_at"]).replace("Z", "+00:00"))
        except Exception:
            written = now - timedelta(days=KEEPALIVE_DAYS + 1)
        if now - written < timedelta(days=KEEPALIVE_DAYS):
            print("  unchanged", flush=True)
            return False
        print(f"  unchanged, but {KEEPALIVE_DAYS} days old: rewriting the date", flush=True)
    doc = {"format": FORMAT, "id": aset["id"], "name": aset["name"], "award": aset["wikidata_award"], "since": since,
           "updated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "source": "Wikidata (CC0), https://www.wikidata.org", **body}
    out.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def main(wanted):
    DATA.mkdir(parents=True, exist_ok=True)
    index = json.loads((AWARDS / "index.json").read_text(encoding="utf-8"))
    failed = 0
    for name in index.get("files", []):
        aset = json.loads((AWARDS / name).read_text(encoding="utf-8"))
        if wanted and aset.get("id") not in wanted:
            continue
        if not QID.match(str(aset.get("wikidata_award") or "")) or not re.match(r"^[a-z][a-z0-9_]*$", str(aset.get("id") or "")):
            print(f"{name}: not a valid award set, skipped", flush=True)
            continue
        try:
            build(aset)
        except Exception as e:
            failed += 1
            print(f"{aset.get('name')}: failed ({e}); keeping the old file", flush=True)
        time.sleep(5)  # one query at a time, gently
    return 1 if failed and failed == len(index.get("files", [])) else 0


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
