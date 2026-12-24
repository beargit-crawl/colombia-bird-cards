"""Export the tour checklist to data/checklist.csv and fetch iNaturalist info + photos for
checklist species that are not in the eBird hotspot data.

Usage: python tools/fetch_checklist_extras.py   (needs openpyxl + pillow)
"""
import csv, json, os, re, time, urllib.parse, urllib.request
import openpyxl
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLSX = os.path.join(ROOT, "documents", "Epic Andes + Anaime Checklist .xlsx")
CSV = os.path.join(ROOT, "data", "checklist.csv")
RAW = os.path.join(ROOT, "data", "ebird_raw.txt")
INAT = os.path.join(ROOT, "data", "inat.json")
EXTRA = os.path.join(ROOT, "data", "inat_extra.json")
IMG = os.path.join(ROOT, "docs", "img")
UA = {"User-Agent": "ColombiaBirdStudy/1.0 (personal flashcard app)"}
# checklist name -> eBird code already in the data, where names differ
ALIAS = {"Yellow Warbler": "yelwar1", "Southern Beardless-Tyrannulet": "soubet6"}

norm = lambda s: re.sub(r"[^a-z]", "", (s or "").lower())


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except Exception:
            if i == 3:
                raise
            time.sleep(3 * (i + 1))


def main():
    ws = openpyxl.load_workbook(XLSX, data_only=True).active
    rows = [r for r in ws.iter_rows(min_row=2, values_only=True) if r[0] is not None and r[1]]
    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order", "name", "sci", "status"])
        for r in rows:
            w.writerow([int(r[0]), r[1].strip(), (r[2] or "").strip(), (r[3] or "").strip()])
    print("checklist rows:", len(rows))

    inat = json.load(open(INAT, encoding="utf-8"))
    codes = {}
    for line in open(RAW, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        c, n, _ = line.split("|")
        codes[norm(n)] = c
        codes[norm(inat.get(c, {}).get("sci"))] = c
    extra = json.load(open(EXTRA, encoding="utf-8")) if os.path.exists(EXTRA) else {}
    for r in rows:
        name, sci = r[1].strip(), (r[2] or "").strip()
        if name in ALIAS or codes.get(norm(sci)) or codes.get(norm(name)):
            continue
        code = "x" + re.sub(r"[^a-z]", "", sci.lower())[:12]
        if code in extra:
            continue
        data = json.loads(get("https://api.inaturalist.org/v1/taxa?" + urllib.parse.urlencode(
            {"q": sci, "rank": "species", "iconic_taxa": "Aves", "per_page": 5})))
        res = [t for t in data["results"] if norm(t["name"]) == norm(sci)] or data["results"]
        t = res[0] if res else {}
        p = t.get("default_photo") or {}
        extra[code] = {"name": name, "sci": sci, "taxon_id": t.get("id"), "photo": p.get("medium_url"),
                       "attr": p.get("attribution"), "license": p.get("license_code"),
                       "iucn": (t.get("conservation_status") or {}).get("status"), "wiki": t.get("wikipedia_url")}
        dest = os.path.join(IMG, code + ".jpg")
        if p.get("medium_url"):
            open(dest, "wb").write(get(p["medium_url"]))
            im = Image.open(dest).convert("RGB")
            im.thumbnail((560, 560))
            im.save(dest, "JPEG", quality=78, optimize=True, progressive=True)
        print(code, name, "->", t.get("name"), "photo" if p else "NO PHOTO")
        time.sleep(1)
    json.dump(extra, open(EXTRA, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
    print("extras:", len(extra))


if __name__ == "__main__":
    main()
