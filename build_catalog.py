#!/usr/bin/env python3
"""Turns avatars.csv and settings.json into catalog.json, the file the world downloads.

    python3 build_catalog.py            check everything and write catalog.json
    python3 build_catalog.py --check    only check

Nothing is written while there are mistakes; each one is listed with its line number.
"""
import csv, datetime, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ID = re.compile(r"avtr_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
COLUMNS = ["id", "name", "creator", "category", "tags", "devices", "about", "added"]
LIMITS = {"name": 60, "creator": 40, "category": 18, "tags": 200, "about": 400}
MOST_CATEGORIES, MOST_FEATURED, MOST_NEWS, MOST_AVATARS = 8, 8, 4, 8000


def clean(text):
    return " ".join((text or "").split())


def build(csv_text, settings, today):
    """Returns (catalog, mistakes)."""
    bad, rows, seen = [], [], {}
    reader = csv.DictReader(csv_text.lstrip("\ufeff").splitlines())
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        return None, ["avatars.csv: missing column(s) " + ", ".join(missing)]
    blocked = settings.get("blocked", [])
    for row in reader:
        line = reader.line_num
        r = {c: clean(row.get(c)) for c in COLUMNS}
        if not any(r.values()):
            continue
        say = lambda m: bad.append(f"avatars.csv line {line}: {m}")
        if row.get(None):
            say("too many columns; put text that contains commas in double quotes")
            continue
        found = ID.search(r["id"].lower())  # a vrchat.com link works too
        if not found:
            say(f"'{r['id']}' has no avatar ID (avtr_...)")
            continue
        r["id"] = found.group()
        if r["id"] in seen:
            say(f"same avatar as line {seen[r['id']]}")
        seen.setdefault(r["id"], line)
        if not r["name"]:
            say("name is missing")
        if not r["creator"]:
            say("creator is missing; every avatar needs a credit")
        for c, most in LIMITS.items():
            if len(r[c]) > most:
                say(f"{c} is longer than {most} characters")
        if any(ch in r["name"] + r["creator"] + r["about"] + r["category"] for ch in "<>"):
            say("the characters < and > are not allowed")
        words = set(re.split(r"[\s,+/;]+", r["devices"].lower())) - {""}
        if words - {"pc", "quest", "android"} or not words:
            say(f"devices must be pc, quest or both, not '{r['devices']}'")
        r["on"] = (1 if "pc" in words else 0) + (2 if words & {"quest", "android"} else 0)
        try:
            r["day"] = datetime.date.fromisoformat(r["added"]) if r["added"] else datetime.date.min
        except ValueError:
            say(f"added must look like {today}, not '{r['added']}'")
            r["day"] = datetime.date.min
        rows.append(r)
    rows.sort(key=lambda r: (r["name"].casefold(), r["id"]))
    shown = [r for r in rows if r["id"] not in blocked]
    categories = sorted({r["category"] for r in shown if r["category"]}, key=str.casefold)
    if len({c.casefold() for c in categories}) < len(categories):
        bad.append("avatars.csv: the same category is written in two ways, for example 'Robot' and 'robot'")
    if len(categories) > MOST_CATEGORIES:
        bad.append(f"avatars.csv: {len(categories)} categories, but the screens have room for {MOST_CATEGORIES}: " + ", ".join(categories))
    if len(shown) > MOST_AVATARS:
        bad.append(f"avatars.csv: {len(shown)} avatars, but the world shows at most {MOST_AVATARS}")
    ids = {r["id"] for r in shown}
    featured = settings.get("featured", [])
    if len(featured) > MOST_FEATURED:
        bad.append(f"settings.json: {len(featured)} featured avatars, but there are {MOST_FEATURED} bays")
    bad += [f"settings.json: featured avatar {f} is not in avatars.csv, or it is blocked" for f in featured if f not in ids]
    bad += [f"settings.json: '{b}' in blocked is not an avatar ID" for b in blocked if not ID.fullmatch(b)]
    news = settings.get("news", [])
    if len(news) > MOST_NEWS:
        bad.append(f"settings.json: {len(news)} news items, but the panel has room for {MOST_NEWS}")
    bad += [f"settings.json: news item {i + 1} needs a title and a text" for i, n in enumerate(news) if not (n.get("title") and n.get("text"))]
    avatars = []
    for r in shown:
        a = {"id": r["id"], "name": r["name"], "by": r["creator"], "on": r["on"]}
        if r["category"]: a["cat"] = categories.index(r["category"])
        if r["tags"] or r["category"]: a["tags"] = clean(r["tags"].replace(",", " ") + " " + r["category"])
        if r["about"]: a["about"] = r["about"]
        avatars.append(a)
    newest = sorted(range(len(shown)), key=lambda i: (-shown[i]["day"].toordinal(), i))
    return {"format": 1, "updated": str(today), "categories": categories, "featured": featured, "blocked": blocked, "news": news, "newest": newest, "avatars": avatars}, bad


def main():
    try:
        settings = json.loads((HERE / "settings.json").read_text("utf-8"))
    except ValueError as e:
        sys.exit(f"settings.json is not valid: {e}")
    catalog, bad = build((HERE / "avatars.csv").read_text("utf-8"), settings, datetime.date.today())
    if bad:
        print(f"{len(bad)} problem(s), nothing written:\n  " + "\n  ".join(bad))
        sys.exit(1)
    if "--check" in sys.argv:
        print(f"All good: {len(catalog['avatars'])} avatars")
        return
    text = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    (HERE / "catalog.json").write_text(text, "utf-8")
    inside = HERE.parent / "Assets/PhoenixAvatars/Data"  # the copy built into the world; absent in the published repository
    if inside.is_dir():
        (inside / "catalog.json").write_text(text, "utf-8")
    print(f"catalog.json written: {len(catalog['avatars'])} avatars, {len(text.encode()) // 1024 + 1} KB")


if __name__ == "__main__":
    main()
