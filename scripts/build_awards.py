#!/usr/bin/env python3
"""Build awards/data/<id>.json from Wikidata, once a day (GitHub Actions:
.github/workflows/awards.yml), so each Simposter downloads a ready file in
about a second instead of running a Wikidata query that can take a minute.

For each award set in awards/index.json (Oscars, Emmys, Golden Globes...),
one SPARQL query lists every nomination (P1411) and win (P166) in the award's
categories at ceremonies of the set's last N years, on the title or on a
person "for work" (P1686) the title. It's the same query Simposter runs
itself when this file is missing or old (backend/awards_season.py).

Wikidata is thin for some awards (for the Golden Globes and Emmys it often
lists only the wins), so a set can also name the award's ceremony pages on
English Wikipedia ("wikipedia": ["{ordinal} Golden Globe Awards"]). Each
page's "Winners and nominees" tables are read (the winner is the bold entry),
every nominated work is matched to Wikidata by the article it links to (so
to its TMDb and IMDb IDs, never by name), and the page replaces Wikidata's
statements for that ceremony. The next ceremony's page is read too, once
its nominations are out. Needs beautifulsoup4 (pip install beautifulsoup4);
without it, or when a page can't be read, Wikidata's statements are kept.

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
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"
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


def get_json(url, params, tries=3):
    url = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    for n in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if n + 1 == tries:
                raise
            time.sleep(5 * (n + 1))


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


# --------------------------------------------------------------------------
# Wikipedia ceremony pages
# --------------------------------------------------------------------------

def ordinal(n):
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def ceremony_number(label):
    m = re.match(r"^(\d+)(st|nd|rd|th)\b", str(label or ""))
    return int(m.group(1)) if m else None


def wikipedia_html(title):
    """(page title, HTML) of an English Wikipedia article, or (None, None)."""
    data = get_json(WIKIPEDIA_API, {"action": "parse", "page": title, "prop": "text", "redirects": 1,
                                    "format": "json", "formatversion": 2})
    if "error" in data:
        return None, None
    return data["parse"]["title"], data["parse"]["text"]


def wikidata_items(titles):
    """{article title: QID} for English Wikipedia titles (following redirects)."""
    out = {}
    titles = list(dict.fromkeys(t for t in titles if t))
    for i in range(0, len(titles), 50):
        chunk = titles[i:i + 50]
        data = get_json(WIKIPEDIA_API, {"action": "query", "titles": "|".join(chunk), "redirects": 1,
                                        "prop": "pageprops", "ppprop": "wikibase_item", "format": "json",
                                        "formatversion": 2})
        q = data.get("query", {})
        back = {}
        for m in q.get("normalized", []) + q.get("redirects", []):
            back.setdefault(m["to"], []).append(m["from"])
        for page in q.get("pages", []):
            item = (page.get("pageprops") or {}).get("wikibase_item")
            if not item:
                continue
            names = [page["title"]]
            while names:
                name = names.pop()
                out[name] = item
                names += back.get(name, [])
        time.sleep(0.5)
    return out


def wikidata_claims(qids, props=("P4947", "P4983", "P345", "P585")):
    """{QID: {prop: first value}} for the given items."""
    out = {}
    qids = list(dict.fromkeys(q for q in qids if q))
    for i in range(0, len(qids), 50):
        data = get_json(WIKIDATA_API, {"action": "wbgetentities", "ids": "|".join(qids[i:i + 50]), "props": "claims",
                                       "format": "json"})
        for qid_, ent in (data.get("entities") or {}).items():
            vals = {}
            for p in props:
                for c in (ent.get("claims") or {}).get(p, []):
                    dv = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                    if dv is None:
                        continue
                    vals[p] = dv.get("time", "")[1:11] if isinstance(dv, dict) else str(dv)
                    break
            out[qid_] = vals
        time.sleep(0.5)
    return out


def _link_title(a):
    href = a.get("href") or ""
    if not href.startswith("/wiki/") or ":" in href[6:].split("#")[0]:
        return None
    return urllib.parse.unquote(href[6:].split("#")[0]).replace("_", " ")


PERFORMANCE = re.compile(r"\b(actor|actress|performance|performer|lead|supporting|host)\b", re.I)


def parse_ceremony(html):
    """[(category, work article, person article or None, won)] from a
    ceremony page's "Winners and nominees" tables. In each table cell the
    category is the bold header; the winner is the bold top entry and the
    other nominees are listed under it."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    # Wikipedia links a work only the first time; later mentions are plain
    # italics. Their text is matched to a work linked elsewhere on the page.
    by_text = {}
    for a in soup.select("i a"):
        t = _link_title(a)
        if t:
            by_text.setdefault(a.get_text(" ", strip=True), t)
    out = []
    for td in soup.select("table.wikitable td"):
        head = td.find(["div", "p"], recursive=False) or td.find("b")
        lists = td.find_all("ul", recursive=False)
        if not head or not lists:
            continue
        a = head.find("a")
        category = (a.get_text(" ", strip=True) if a else head.get_text(" ", strip=True)).strip()
        if not category:
            continue
        for li in td.select("li"):
            own = BeautifulSoup(str(li), "html.parser").li
            for sub in own.find_all("ul"):
                sub.decompose()
            works = []
            for it in own.find_all("i"):
                a = it.find("a")
                w = _link_title(a) if a else by_text.get(it.get_text(" ", strip=True))
                if w:
                    works.append(w)
            if not works:
                continue
            people = [_link_title(x) for x in own.find_all("a") if not x.find_parent("i")]
            people = [p for p in people if p]
            won = bool(own.find("b")) or "\u2021" in own.get_text()
            out.append((category, works[0], people[0] if people and PERFORMANCE.search(category) else None, won))
    return out


def from_wikipedia(aset, body, since):
    """Replace Wikidata's statements with each ceremony page's, where the
    page can be read. Changes body in place; returns how many ceremonies."""
    try:
        import bs4  # noqa: F401
    except ImportError:
        print("  beautifulsoup4 isn't installed: Wikidata only", flush=True)
        return 0
    patterns = aset.get("wikipedia") or []
    if not patterns:
        return 0
    numbers = [n for n in (ceremony_number(c[0]) for c in body["ceremonies"].values()) if n]
    if not numbers:
        return 0
    top, years = max(numbers), int(aset.get("years") or 10)
    replaced = 0
    for n in range(top - years, top + 2):
        rows, ceremony_title = [], None
        for pattern in patterns:
            title = pattern.replace("{ordinal}", ordinal(n))
            try:
                page_title, html = wikipedia_html(title)
            except Exception as e:
                print(f"  {title}: couldn't read ({e})", flush=True)
                page_title, html = None, None
            if not html:
                continue
            ceremony_title = ceremony_title or page_title
            rows += parse_ceremony(html)
            time.sleep(1)
        if not rows or not ceremony_title:
            continue
        items = wikidata_items([ceremony_title] + [r[1] for r in rows] + [r[2] for r in rows if r[2]])
        cer = items.get(ceremony_title)
        if not cer:
            continue
        claims = wikidata_claims([cer] + [items.get(r[1]) for r in rows])
        day = claims.get(cer, {}).get("P585", "")
        if not day or day < since:
            continue
        new = set()
        for category, work, person, won in rows:
            item = items.get(work)
            if not item:
                continue
            ids = claims.get(item, {})
            t = body["titles"].setdefault(item, ["", "", ""])
            for i, p in enumerate(("P4947", "P4983", "P345")):
                if ids.get(p) and not t[i]:
                    t[i] = ids[p]
            if not any(t):
                del body["titles"][item]
                continue
            cat = "wp:" + category
            body["categories"][cat] = category
            who = items.get(person) or ("wp:" + person) if person else item
            new.add((item, who, cat, cer, 1 if won else 0))
        if not new:
            continue
        body["ceremonies"][cer] = [ceremony_title, day]
        # Wikidata's statements for this ceremony number (also its own items
        # for the same ceremony, like the Creative Arts Emmys) give way.
        same = {q for q, c in body["ceremonies"].items() if q == cer or ceremony_number(c[0]) == n}
        kept = [x for x in body["nominations"] if x[3] not in same]
        for q in same - {cer}:
            body["ceremonies"].pop(q, None)
        body["nominations"] = [list(x) for x in sorted({tuple(x) for x in kept} | new)]
        wins = sum(1 for x in new if x[4])
        print(f"  {ceremony_title} ({day}): {len(new)} nominations, {wins} won, from Wikipedia", flush=True)
        replaced += 1
    used = {x[2] for x in body["nominations"]}
    body["categories"] = dict(sorted((k, v) for k, v in body["categories"].items() if k in used))
    used = {x[0] for x in body["nominations"]}
    body["titles"] = dict(sorted((k, v) for k, v in body["titles"].items() if k in used))
    body["ceremonies"] = dict(sorted(body["ceremonies"].items()))
    return replaced


def build(aset):
    out = DATA / f"{aset['id']}.json"
    since = date(date.today().year - int(aset.get("years") or 10), 1, 1).isoformat()
    t0 = time.time()
    body = compact(ask(sparql(aset["wikidata_award"], since)))
    from_wikipedia(aset, body, since)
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
           "updated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "source": "Wikidata (CC0), https://www.wikidata.org" + (
               "; nominees from the ceremony pages of English Wikipedia, https://en.wikipedia.org"
               if aset.get("wikipedia") else ""), **body}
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
