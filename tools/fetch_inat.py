"""Look up each species on iNaturalist (sci name, photo, attribution) and download one image.

Usage: python tools/fetch_inat.py
Reads data/ebird_raw.txt, writes data/inat.json and docs/img/<code>.jpg
Resumable: skips species already in inat.json / images already downloaded.
"""
import json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "ebird_raw.txt")
OUT = os.path.join(ROOT, "data", "inat.json")
IMG = os.path.join(ROOT, "docs", "img")
UA = {"User-Agent": "ColombiaBirdStudy/1.0 (personal flashcard app)"}
os.makedirs(IMG, exist_ok=True)


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:  # noqa
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def norm(s):
    return re.sub(r"[^a-z]", "", s.lower())


def lookup(name):
    """Return best Aves species taxon for an eBird common name."""
    queries = [name, name.replace("-", " ")]
    for q in queries:
        url = "https://api.inaturalist.org/v1/taxa?" + urllib.parse.urlencode(
            {"q": q, "rank": "species", "iconic_taxa": "Aves", "per_page": 10})
        data = json.loads(get(url))
        res = [t for t in data.get("results", []) if t.get("iconic_taxon_name") == "Aves"]
        if not res:
            continue
        exact = [t for t in res if norm(t.get("preferred_common_name") or "") == norm(name)
                 or norm(t.get("matched_term") or "") == norm(name)]
        return (exact or res)[0], bool(exact)
    return None, False


def main():
    species = []
    for line in open(RAW, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        code, name, _ = line.rstrip("\n").split("|")
        species.append((code, name))
    out = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for i, (code, name) in enumerate(species):
        rec = out.get(code)
        if rec is None:
            try:
                t, exact = lookup(name)
            except Exception as e:
                print(f"[{i}] {code} lookup error {e}", flush=True)
                continue
            if t is None:
                rec = {"name": name, "sci": None}
            else:
                p = t.get("default_photo") or {}
                rec = {
                    "name": name,
                    "sci": t.get("name"),
                    "inat_name": t.get("preferred_common_name"),
                    "exact": exact,
                    "taxon_id": t.get("id"),
                    "photo": p.get("medium_url"),
                    "attr": p.get("attribution"),
                    "license": p.get("license_code"),
                    "iucn": (t.get("conservation_status") or {}).get("status"),
                    "wiki": t.get("wikipedia_url"),
                }
            out[code] = rec
            time.sleep(1.0)
            if i % 20 == 0:
                json.dump(out, open(OUT, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
        dest = os.path.join(IMG, code + ".jpg")
        if rec.get("photo") and not os.path.exists(dest):
            try:
                open(dest, "wb").write(get(rec["photo"]))
            except Exception as e:
                print(f"[{i}] {code} image error {e}", flush=True)
        if i % 50 == 0:
            print(f"[{i}/{len(species)}] {name} -> {rec.get('sci')} exact={rec.get('exact')}", flush=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
    bad = [(c, r["name"], r.get("inat_name")) for c, r in out.items() if not r.get("exact")]
    print("DONE. non-exact matches:", len(bad))
    for b in bad:
        print("  ", b)


if __name__ == "__main__":
    main()
