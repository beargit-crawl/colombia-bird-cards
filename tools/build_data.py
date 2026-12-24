"""Build docs/data.js from eBird frequencies + iNaturalist lookups + itinerary + tour checklist + life list.

Usage: python -I tools/build_data.py
"""
import csv, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "ebird_raw.txt")            # stops 1-11
ATUNCELA = os.path.join(ROOT, "data", "ebird_atuncela.txt")  # stop 12
INAT = os.path.join(ROOT, "data", "inat.json")
EXTRA = os.path.join(ROOT, "data", "inat_extra.json")        # checklist species with no eBird hotspot data
CHECKLIST = os.path.join(ROOT, "data", "checklist.csv")
LIFE = os.path.join(ROOT, "documents", "ebird_world_life_list.csv")
IMG = os.path.join(ROOT, "docs", "img")
OUT = os.path.join(ROOT, "docs", "data.js")

STOPS = [
    {"id": 1, "name": "La Florida & KM 18 (Cali)", "region": "Cauca Valley"},
    {"id": 2, "name": "San Cipriano", "region": "Chocó"},
    {"id": 3, "name": "Anchicayá – Doña Dora", "region": "Chocó"},
    {"id": 4, "name": "Laguna de Sonso (Buga)", "region": "Cauca Valley"},
    {"id": 5, "name": "Montezuma Road (Tatamá NP)", "region": "Western Andes"},
    {"id": 6, "name": "Tinamú Reserve", "region": "Central Andes"},
    {"id": 7, "name": "Río Blanco Reserve", "region": "Central Andes"},
    {"id": 8, "name": "Hacienda El Bosque", "region": "Central Andes"},
    {"id": 9, "name": "Páramo del Ruiz & Termales", "region": "Páramo"},
    {"id": 10, "name": "Otún Quimbaya", "region": "Central Andes"},
    {"id": 11, "name": "Anaime – Yellow-eared Parrot Res. & Retorno de los Colibríes", "region": "Central Andes"},
    {"id": 12, "name": "Atuncela dry forest", "region": "Cauca Valley"},
]
REGIONS = ["Cauca Valley", "Chocó", "Western Andes", "Central Andes", "Páramo"]

# From the Working Itinerary (Jan 4-17, 2027)
DAYS = [
    {"day": 1, "date": "Jan 4", "title": "Arrival – La Florida Reserve", "stops": [1]},
    {"day": 2, "date": "Jan 5", "title": "San Cipriano (Chocó lowlands)", "stops": [2]},
    {"day": 3, "date": "Jan 6", "title": "Doña Dora – upper Anchicayá", "stops": [3]},
    {"day": 4, "date": "Jan 7", "title": "KM 18 – Atuncela → Anaime", "stops": [1, 12]},
    {"day": 5, "date": "Jan 8", "title": "Yellow-eared Parrot reserve (Anaime)", "stops": [11]},
    {"day": 6, "date": "Jan 9", "title": "Retorno de los Colibríes → Otún Quimbaya", "stops": [11]},
    {"day": 7, "date": "Jan 10", "title": "Otún Quimbaya → Termales del Ruiz", "stops": [10, 9]},
    {"day": 8, "date": "Jan 11", "title": "Páramo del Ruiz & Hacienda El Bosque", "stops": [9, 8]},
    {"day": 9, "date": "Jan 12", "title": "Río Blanco → Tinamú", "stops": [7, 6]},
    {"day": 10, "date": "Jan 13", "title": "Tinamú → Montezuma", "stops": [6, 5]},
    {"day": 11, "date": "Jan 14", "title": "Montezuma – upper road", "stops": [5]},
    {"day": 12, "date": "Jan 15", "title": "Montezuma – mid/lower road", "stops": [5]},
    {"day": 13, "date": "Jan 16", "title": "½ day Montezuma → Buga", "stops": [5]},
    {"day": 14, "date": "Jan 17", "title": "Laguna de Sonso → Cali airport", "stops": [4]},
]

# Species highlighted in the tour description, keyed by stop (eBird names)
TARGETS = {
    1: "Chestnut Wood-Quail|Little Tinamou|Multicolored Tanager|Blue-headed Sapphire|Metallic-green Tanager|"
       "Saffron-crowned Tanager|Golden-naped Tanager|Black-capped Tanager|Blue-winged Mountain Tanager|"
       "Violet-tailed Sylph|Purple-throated Woodstar|White-booted Racket-tail|Tourmaline Sunangel|"
       "Tawny-bellied Hermit|White-throated Daggerbill",
    2: "Five-colored Barbet|Black-tipped Cotinga|Saffron-headed Parrot|Stub-tailed Antbird|Esmeraldas Antbird|"
       "Bicolored Antbird|Spotted Antbird|Pacific Antwren|Purple-throated Fruitcrow|Thicket Antpitta|"
       "Broad-billed Motmot|Tawny-crested Tanager",
    3: "Choco Brushfinch|Toucan Barbet|Golden-collared Honeycreeper|Yellow-collared Chlorophonia|Tatama Tapaculo|"
       "Grayish Piculet|Crested Ant-Tanager|Parker's Antbird|Rufous-throated Tanager|Lyre-tailed Nightjar",
    4: "Grayish Piculet|Apical Flycatcher|Bar-crested Antshrike|Cinereous Becard|Dwarf Cuckoo|Dark-billed Cuckoo|"
       "Striped Cuckoo|Comb Duck|Jet Antbird|Ultramarine Grosbeak|Blackish Rail|Spectacled Parrotlet|"
       "Fulvous Whistling-Duck|White-faced Whistling-Duck|Black-bellied Whistling-Duck|Blue-winged Teal|"
       "Buff-necked Ibis|Ruby-topaz Hummingbird|Horned Screamer",
    5: "Gold-ringed Tanager|Tanager Finch|Munchique Wood-Wren|Black Solitaire|Fulvous-dotted Treerunner|"
       "Orange-breasted Fruiteater|Beautiful Jay|Chestnut-bellied Flowerpiercer|Dusky Starfrontlet|"
       "White-faced Nunbird|Greater Scythebill|Purplish-mantled Tanager|Glistening-green Tanager|"
       "Dusky Chlorospingus|Black-chinned Mountain Tanager|Crested Quetzal|Choco Brushfinch|"
       "Yellow-collared Chlorophonia|Bronze-olive Pygmy-Tyrant|Semicollared Hawk|Cloud-forest Pygmy-Owl|"
       "Ochre-breasted Antpitta|Barred Fruiteater|Black-and-gold Tanager|Crested Ant-Tanager|Bicolored Antvireo|"
       "Tatama Tapaculo|Choco Vireo|Parker's Antbird|Indigo Flowerpiercer|Violet-tailed Sylph|"
       "Yellow-breasted Antpitta|Golden-winged Manakin|Club-winged Manakin",
    6: "Rufous-tailed Hummingbird|Black-throated Mango|White-vented Plumeleteer|Steely-vented Hummingbird|"
       "Green Hermit|Little Tinamou|Blue-headed Parrot|Acorn Woodpecker|Flame-rumped Tanager|Blue-necked Tanager|"
       "Common Potoo|Brown-throated Parakeet|Giant Cowbird|Cocoa Thrush|Grayish Piculet|Tropical Screech-Owl|"
       "Moustached Puffbird|Golden-collared Manakin",
    7: "Masked Saltator|Bicolored Antpitta|Brown-banded Antpitta|Chestnut Wood-Quail|Rusty-faced Parrot|"
       "Chestnut-crowned Antpitta|Slate-crowned Antpitta|White-throated Daggerbill|Gray-browed Brushfinch|"
       "Tyrannine Woodcreeper|Crimson-mantled Woodpecker|Bar-bellied Woodpecker|Powerful Woodpecker|"
       "Golden-plumed Parakeet|Scarlet-fronted Parakeet|White-throated Quail-Dove|Pale-footed Swallow|"
       "Strong-billed Woodcreeper|Grass-green Tanager|Blue-winged Mountain Tanager|Stygian Owl|Andean Pygmy-Owl",
    8: "Crescent-faced Antpitta|Gray-breasted Mountain-Toucan|Equatorial Antpitta|Golden-fronted Whitestart|"
       "Pearled Treerunner|Mountain Velvetbreast|Barred Fruiteater",
    9: "Buffy Helmetcrest|Rufous-fronted Parakeet|Buff-banded Mountain Tanager|Tawny Antpitta|"
       "White-chinned Thistletail|Stout-billed Cinclodes|Black-chested Buzzard-Eagle|Andean Condor|"
       "Many-striped Canastero|Paramo Seedeater|Noble Snipe|Black Flowerpiercer",
    10: "Cauca Guan|Red-ruffed Fruitcrow|Golden-plumed Parakeet|Moustached Antpitta|Hooded Antpitta|Torrent Duck|"
        "Stiles's Tapaculo",
    11: "Tolima Dove|Tolima Blossomcrown|Yellow-headed Brushfinch|White-tipped Sicklebill|Indigo-winged Parrot|"
        "Yellow-eared Parrot|Rufous-fronted Parakeet|Brown-banded Antpitta|Masked Mountain Tanager|"
        "Black-and-chestnut Eagle",
    12: "Apical Flycatcher|Grayish Piculet|Colombian Chachalaca|Scrub Tanager",
}
# Near-endemics (the checklist marks true endemics itself)
NEAR_ENDEMIC = ("Violet-tailed Sylph|Purple-throated Woodstar|Five-colored Barbet|Black-tipped Cotinga|Stub-tailed Antbird|"
                "Rufous-throated Tanager|Tanager Finch|Black Solitaire|Fulvous-dotted Treerunner|Beautiful Jay|"
                "Purplish-mantled Tanager|Glistening-green Tanager|Dusky Chlorospingus|Black-chinned Mountain Tanager|"
                "Bicolored Antvireo|Choco Vireo|Indigo Flowerpiercer|Yellow-breasted Antpitta|Club-winged Manakin|"
                "Bicolored Antpitta|White-throated Daggerbill|Moustached Antpitta|Golden-plumed Parakeet|"
                "Crescent-faced Antpitta|Masked Saltator|Choco Brushfinch|Toucan Barbet|Velvet-purple Coronet|"
                "Scrub Tanager|Black-headed Brushfinch")
EXTRA_ENDEMIC = "Turquoise Dacnis|Yellow-eared Parrot|Indigo-winged Parrot|Munchique Wood-Wren"  # in case checklist omits
STATUS_IUCN = {"casi amenazada": "nt", "vulnerable": "vu", "en peligro": "en", "en peligro critico": "cr"}
ALIAS = {"Yellow Warbler": "yelwar1", "Southern Beardless-Tyrannulet": "soubet6"}

LIKELY, POSSIBLE, SCARCE, RARE = 3, 2, 1, 0


def tier(jan, yr):
    if jan >= 7: return LIKELY
    if jan >= 4: return POSSIBLE
    if jan >= 1: return SCARCE
    if yr >= 5: return RARE
    return None


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def deaccent(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


def main():
    inat = json.load(open(INAT, encoding="utf-8"))
    extra = json.load(open(EXTRA, encoding="utf-8")) if os.path.exists(EXTRA) else {}

    life_sci, life_com = set(), set()
    if os.path.exists(LIFE):
        for r in csv.DictReader(open(LIFE, encoding="utf-8-sig")):
            if r.get("Category", "species") not in ("species", "issf", "form"):
                continue
            life_sci.add(norm(r["Scientific Name"]))
            life_sci.add(norm(" ".join(r["Scientific Name"].split()[:2])))
            life_com.add(norm(r["Common Name"]))

    # base species from eBird stops 1-11 (+ stop 12)
    species = {}
    order = 0
    for line in open(RAW, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        code, name, digits = line.rstrip("\n").split("|")
        order += 1
        lv = [int(c) for c in digits]
        st = {}
        for i in range(11):
            t = tier(lv[2 * i], lv[2 * i + 1])
            if t is not None:
                st[i + 1] = t
        species[code] = {"c": code, "n": name, "o": order, "st": st, "s": inat.get(code, {}).get("sci") or "",
                         "info": inat.get(code, {})}
    for line in open(ATUNCELA, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        code, name, d = line.rstrip("\n").split("|")
        t = tier(int(d[0]), int(d[1]))
        if t is not None and code in species:
            species[code]["st"][12] = t

    # tour checklist
    by_sci = {norm(v["s"]): k for k, v in species.items() if v["s"]}
    by_com = {norm(v["n"]): k for k, v in species.items()}
    ck_status = {}
    for r in csv.DictReader(open(CHECKLIST, encoding="utf-8")):
        code = ALIAS.get(r["name"]) or by_sci.get(norm(r["sci"])) or by_com.get(norm(r["name"]))
        if not code:
            code = next((k for k, v in extra.items() if norm(v["sci"]) == norm(r["sci"])), None)
            if not code:
                print("checklist species without data:", r["name"])
                continue
            info = extra[code]
            # slot extras into taxonomic order using checklist order (approximate)
            species[code] = {"c": code, "n": r["name"], "o": None, "st": {}, "s": r["sci"], "info": info,
                             "ck_order": int(r["order"])}
        species[code]["ck"] = int(r["order"])
        ck_status[code] = deaccent(r["status"])
    # place extras: after the checklist neighbour that precedes them
    ck_sorted = sorted((v["ck"], k) for k, v in species.items() if v.get("ck"))
    prev_o = 0
    for ckn, k in ck_sorted:
        if species[k]["o"] is None:
            species[k]["o"] = prev_o + 0.5
        prev_o = species[k]["o"]

    stop_days = {}
    for d in DAYS:
        for s in d["stops"]:
            stop_days.setdefault(s, []).append(d["day"])
    targets = {}
    for s, names in TARGETS.items():
        for n in names.split("|"):
            targets.setdefault(norm(n), set()).update(stop_days.get(s, []))
    near = {norm(n) for n in NEAR_ENDEMIC.split("|")}
    extra_e = {norm(n) for n in EXTRA_ENDEMIC.split("|")}

    birds, unmatched = [], set(targets)
    for code, v in sorted(species.items(), key=lambda kv: kv[1]["o"]):
        nk = norm(v["n"])
        unmatched.discard(nk)
        st, ck = v["st"], v.get("ck", 0)
        tdays = sorted(targets.get(nk, []))
        if not st and not ck and not tdays:
            continue
        status = ck_status.get(code, "")
        e = "E" if ("endemico" in status or nk in extra_e) else ("NE" if nk in near else "")
        iucn = next((val for key, val in STATUS_IUCN.items() if key in status), "") or (v["info"].get("iucn") or "")
        days = sorted({d["day"] for d in DAYS if any(s in st for s in d["stops"])} | set(tdays))
        birds.append({
            "c": code, "n": v["n"], "s": v["s"], "o": v["o"],
            "st": st, "d": days, "b": max(st.values()) if st else -1,
            "t": tdays, "e": e, "ck": ck,
            "intro": "introduc" in status,
            "seen": norm(v["s"]) in life_sci or nk in life_com,
            "img": os.path.exists(os.path.join(IMG, code + ".jpg")),
            "a": v["info"].get("attr") or "", "w": v["info"].get("wiki") or "",
            "iucn": iucn if iucn in ("nt", "vu", "en", "cr") else "",
        })
    data = {"stops": STOPS, "regions": REGIONS, "days": DAYS, "birds": birds, "built": "2026-12-23",
            "source": "eBird bar charts (all years, January) for 36 tour hotspots + Icaro Birding tour checklist"}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("window.TOUR_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    ckb = [b for b in birds if b["ck"]]
    print(f"birds={len(birds)} on_checklist={len(ckb)} seen={sum(b['seen'] for b in birds)} "
          f"lifers_on_checklist={sum(not b['seen'] for b in ckb)}")
    print("not on checklist by tier:", {t: sum(1 for b in birds if not b['ck'] and b['b'] == t) for t in (3, 2, 1, 0)})
    print("checklist birds with no eBird data:", sum(1 for b in ckb if not b["st"]))
    print("E:", sum(b["e"] == "E" for b in birds), "NE:", sum(b["e"] == "NE" for b in birds),
          "missing images:", sum(not b["img"] for b in birds), "targets unmatched:", sorted(unmatched))


if __name__ == "__main__":
    main()
