"""Build app/data.js from eBird frequencies + iNaturalist lookups + itinerary + life list.

Usage: python -I tools/build_data.py
"""
import csv, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "ebird_raw.txt")
INAT = os.path.join(ROOT, "data", "inat.json")
LIFE = os.path.join(ROOT, "documents", "ebird_world_life_list.csv")
IMG = os.path.join(ROOT, "app", "img")
OUT = os.path.join(ROOT, "app", "data.js")

# Tour stops (order matches the digit pairs in ebird_raw.txt)
STOPS = [
    {"id": 1, "name": "La Florida & La Araucana (Cali)", "region": "Cauca Valley"},
    {"id": 2, "name": "San Cipriano", "region": "Chocó"},
    {"id": 3, "name": "Anchicayá – Doña Dora", "region": "Chocó"},
    {"id": 4, "name": "Laguna de Sonso (Buga)", "region": "Cauca Valley"},
    {"id": 5, "name": "Montezuma Road (Tatamá NP)", "region": "Western Andes"},
    {"id": 6, "name": "Tinamú Reserve", "region": "Central Andes"},
    {"id": 7, "name": "Río Blanco Reserve", "region": "Central Andes"},
    {"id": 8, "name": "Hacienda El Bosque", "region": "Central Andes"},
    {"id": 9, "name": "Páramo del Ruiz (Los Nevados)", "region": "Páramo"},
    {"id": 10, "name": "Otún Quimbaya", "region": "Central Andes"},
    {"id": 11, "name": "Anaime – Retorno del Colibrí & Fuertes Parrot Res.", "region": "Central Andes"},
]
REGIONS = ["Cauca Valley", "Chocó", "Western Andes", "Central Andes", "Páramo"]

DAYS = [
    {"day": 1, "date": "Jan 4", "title": "Arrival in Cali", "stops": [1]},
    {"day": 2, "date": "Jan 5", "title": "La Florida Reserve & Finca Alejandría", "stops": [1]},
    {"day": 3, "date": "Jan 6", "title": "San Cipriano (Chocó lowlands)", "stops": [2]},
    {"day": 4, "date": "Jan 7", "title": "Upper Anchicayá – Doña Dora", "stops": [3]},
    {"day": 5, "date": "Jan 8", "title": "Laguna de Sonso → Montezuma", "stops": [4]},
    {"day": 6, "date": "Jan 9", "title": "Montezuma – upper elevations", "stops": [5]},
    {"day": 7, "date": "Jan 10", "title": "Montezuma – mid/lower road", "stops": [5]},
    {"day": 8, "date": "Jan 11", "title": "Montezuma AM → Tinamú Reserve", "stops": [5, 6]},
    {"day": 9, "date": "Jan 12", "title": "Río Blanco Reserve", "stops": [6, 7]},
    {"day": 10, "date": "Jan 13", "title": "Hacienda El Bosque & subpáramo", "stops": [8]},
    {"day": 11, "date": "Jan 14", "title": "Páramo del Ruiz → Otún", "stops": [9]},
    {"day": 12, "date": "Jan 15", "title": "Otún Quimbaya → Anaime", "stops": [10]},
    {"day": 13, "date": "Jan 16", "title": "Retorno del Colibrí & Fuertes Parrot Reserve", "stops": [11]},
    {"day": 14, "date": "Jan 17", "title": "Fuertes Parrot Reserve → Cali", "stops": [11]},
]

# Species highlighted in the itinerary PDF, by day (eBird names). Flag: E = Colombian endemic, NE = near-endemic
TARGETS = {
    2: "Chestnut Wood-Quail|Little Tinamou|Multicolored Tanager|Blue-headed Sapphire|Metallic-green Tanager|"
       "Saffron-crowned Tanager|Golden-naped Tanager|Black-capped Tanager|Blue-winged Mountain Tanager|"
       "Violet-tailed Sylph|Purple-throated Woodstar|White-booted Racket-tail|Tourmaline Sunangel|"
       "Tawny-bellied Hermit|White-throated Daggerbill",
    3: "Five-colored Barbet|Black-tipped Cotinga|Saffron-headed Parrot|Stub-tailed Antbird|Esmeraldas Antbird|"
       "Bicolored Antbird|Spotted Antbird|Pacific Antwren|Purple-throated Fruitcrow|Thicket Antpitta|"
       "Broad-billed Motmot|Tawny-crested Tanager",
    4: "Choco Brushfinch|Toucan Barbet|Golden-collared Honeycreeper|Yellow-collared Chlorophonia|Tatama Tapaculo|"
       "Grayish Piculet|Crested Ant-Tanager|Parker's Antbird|Rufous-throated Tanager|Lyre-tailed Nightjar",
    5: "Grayish Piculet|Apical Flycatcher|Bar-crested Antshrike|Cinereous Becard|Dwarf Cuckoo|Dark-billed Cuckoo|"
       "Striped Cuckoo|Comb Duck|Jet Antbird|Ultramarine Grosbeak|Blackish Rail|Spectacled Parrotlet|"
       "Fulvous Whistling-Duck|White-faced Whistling-Duck|Black-bellied Whistling-Duck|Blue-winged Teal|"
       "Buff-necked Ibis|Ruby-topaz Hummingbird|Horned Screamer",
    6: "Gold-ringed Tanager|Tanager Finch|Munchique Wood-Wren|Black Solitaire|Fulvous-dotted Treerunner|"
       "Orange-breasted Fruiteater|Beautiful Jay|Chestnut-bellied Flowerpiercer|Dusky Starfrontlet|"
       "White-faced Nunbird|Greater Scythebill|Purplish-mantled Tanager|Glistening-green Tanager|"
       "Dusky Chlorospingus|Black-chinned Mountain Tanager|Crested Quetzal|Choco Brushfinch|"
       "Yellow-collared Chlorophonia|Bronze-olive Pygmy-Tyrant|Semicollared Hawk|Cloud-forest Pygmy-Owl|"
       "Ochre-breasted Antpitta|Barred Fruiteater",
    7: "Black-and-gold Tanager|Crested Ant-Tanager|Bicolored Antvireo|Tatama Tapaculo|Choco Vireo|Parker's Antbird|"
       "Indigo Flowerpiercer|Violet-tailed Sylph|Yellow-breasted Antpitta|Golden-winged Manakin|Club-winged Manakin",
    8: "Rufous-tailed Hummingbird|Black-throated Mango|White-vented Plumeleteer|Steely-vented Hummingbird|"
       "Green Hermit|Little Tinamou|Blue-headed Parrot|Acorn Woodpecker|Flame-rumped Tanager|Blue-necked Tanager|"
       "Common Potoo|Brown-throated Parakeet|Giant Cowbird|Cocoa Thrush|Grayish Piculet|Tropical Screech-Owl|"
       "Moustached Puffbird|Golden-collared Manakin",
    9: "Masked Saltator|Bicolored Antpitta|Brown-banded Antpitta|Chestnut Wood-Quail|Rusty-faced Parrot|"
       "Chestnut-crowned Antpitta|Slate-crowned Antpitta|White-throated Daggerbill|Gray-browed Brushfinch|"
       "Tyrannine Woodcreeper|Crimson-mantled Woodpecker|Bar-bellied Woodpecker|Powerful Woodpecker|"
       "Golden-plumed Parakeet|Scarlet-fronted Parakeet|White-throated Quail-Dove|Pale-footed Swallow|"
       "Strong-billed Woodcreeper|Grass-green Tanager|Blue-winged Mountain Tanager|Stygian Owl|Andean Pygmy-Owl",
    10: "Crescent-faced Antpitta|Gray-breasted Mountain-Toucan|Equatorial Antpitta|Golden-fronted Whitestart|"
        "Pearled Treerunner|Mountain Velvetbreast|Barred Fruiteater",
    11: "Buffy Helmetcrest|Rufous-fronted Parakeet|Buff-banded Mountain Tanager|Tawny Antpitta|"
        "White-chinned Thistletail|Stout-billed Cinclodes|Black-chested Buzzard-Eagle|Andean Condor|"
        "Many-striped Canastero|Paramo Seedeater|Noble Snipe|Black Flowerpiercer",
    12: "Cauca Guan|Red-ruffed Fruitcrow|Golden-plumed Parakeet|Moustached Antpitta|Hooded Antpitta|Torrent Duck|"
        "Stiles's Tapaculo",
    13: "Tolima Dove|Tolima Blossomcrown|Yellow-headed Brushfinch|White-tipped Sicklebill|Indigo-winged Parrot|"
        "Yellow-eared Parrot|Rufous-fronted Parakeet|Brown-banded Antpitta|Masked Mountain Tanager",
}
# Colombian endemics (E) and near-endemics (NE) relevant to this tour
ENDEMIC = {
    "E": "Chestnut Wood-Quail|Multicolored Tanager|Cauca Guan|Colombian Chachalaca|Grayish Piculet|Apical Flycatcher|"
         "Tolima Dove|Tolima Blossomcrown|Indigo-capped Hummingbird|Yellow-headed Brushfinch|Indigo-winged Parrot|"
         "Rufous-fronted Parakeet|Brown-banded Antpitta|Buffy Helmetcrest|Gold-ringed Tanager|Black-and-gold Tanager|"
         "Munchique Wood-Wren|Chestnut-bellied Flowerpiercer|Dusky Starfrontlet|Crested Ant-Tanager|Parker's Antbird|"
         "Tatama Tapaculo|Stiles's Tapaculo|Red-bellied Grackle|Chami Antpitta|Turquoise Dacnis|Yellow-eared Parrot",
    "NE": "Violet-tailed Sylph|Purple-throated Woodstar|Five-colored Barbet|Black-tipped Cotinga|Stub-tailed Antbird|"
          "Rufous-throated Tanager|Tanager Finch|Black Solitaire|Fulvous-dotted Treerunner|Beautiful Jay|"
          "Purplish-mantled Tanager|Glistening-green Tanager|Dusky Chlorospingus|Black-chinned Mountain Tanager|"
          "Bicolored Antvireo|Choco Vireo|Indigo Flowerpiercer|Yellow-breasted Antpitta|Club-winged Manakin|"
          "Bicolored Antpitta|White-throated Daggerbill|Moustached Antpitta|Golden-plumed Parakeet|"
          "Crescent-faced Antpitta|Masked Saltator|Choco Brushfinch|Toucan Barbet|Velvet-purple Coronet|"
          "Scrub Tanager|Black-headed Brushfinch",
}

LIKELY, POSSIBLE, SCARCE, RARE = 3, 2, 1, 0


def tier(jan, yr):
    if jan >= 7: return LIKELY
    if jan >= 4: return POSSIBLE
    if jan >= 1: return SCARCE
    if yr >= 5: return RARE
    return None


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def main():
    inat = json.load(open(INAT, encoding="utf-8")) if os.path.exists(INAT) else {}
    life_sci, life_com = set(), set()
    if os.path.exists(LIFE):
        for r in csv.DictReader(open(LIFE, encoding="utf-8-sig")):
            if r.get("Category", "species") not in ("species", "issf", "form"):
                continue
            life_sci.add(norm(r["Scientific Name"]))
            # also match on binomial only (drop subspecies)
            life_sci.add(norm(" ".join(r["Scientific Name"].split()[:2])))
            life_com.add(norm(r["Common Name"]))

    name_to_targets = {}
    for day, s in TARGETS.items():
        for n in s.split("|"):
            name_to_targets.setdefault(norm(n), set()).add(day)
    endemic = {}
    for flag, s in ENDEMIC.items():
        for n in s.split("|"):
            endemic[norm(n)] = flag

    birds, unmatched_targets = [], set(name_to_targets)
    order = 0
    for line in open(RAW, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        code, name, digits = line.rstrip("\n").split("|")
        order += 1
        lv = [int(c) for c in digits]
        stops = {}
        for i in range(11):
            t = tier(lv[2 * i], lv[2 * i + 1])
            if t is not None:
                stops[i + 1] = t
        nk = norm(name)
        tdays = sorted(name_to_targets.get(nk, []))
        unmatched_targets.discard(nk)
        if not stops and not tdays:
            continue
        info = inat.get(code, {})
        sci = info.get("sci") or ""
        seen = norm(sci) in life_sci or nk in life_com
        days = sorted({d["day"] for d in DAYS if any(s in stops for s in d["stops"])} | set(tdays))
        best = max(stops.values()) if stops else SCARCE
        birds.append({
            "c": code, "n": name, "s": sci, "o": order,
            "st": stops, "d": days, "b": best,
            "t": tdays, "e": endemic.get(nk, ""),
            "seen": seen,
            "img": os.path.exists(os.path.join(IMG, code + ".jpg")),
            "a": info.get("attr") or "", "w": info.get("wiki") or "",
            "iucn": info.get("iucn") or "",
        })
    data = {"stops": STOPS, "regions": REGIONS, "days": DAYS, "birds": birds,
            "built": "2026-12-10", "source": "eBird bar charts (all years, January weeks) for 35 tour hotspots"}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("window.TOUR_DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    n_seen = sum(b["seen"] for b in birds)
    by = {k: sum(1 for b in birds if b["b"] == k) for k in (3, 2, 1, 0)}
    print(f"birds={len(birds)} seen={n_seen} likely={by[3]} possible={by[2]} scarce={by[1]} rare={by[0]}")
    print("missing images:", sum(not b["img"] for b in birds))
    print("targets not matched:", sorted(unmatched_targets))


if __name__ == "__main__":
    main()
