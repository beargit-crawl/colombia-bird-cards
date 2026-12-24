# Colombia Bird Study – Epic Andes & Anaime, Jan 4–17 2027

Flashcard app for learning the birds you could see on the Icaro Birding tour.

## What's here

| Path | What it is |
|---|---|
| `documents/` | Tour itinerary PDF (+ extracted text) and your eBird life list |
| `data/ebird_raw.txt` | January frequencies for every species at each tour stop, from eBird bar charts |
| `data/inat.json` | Scientific names, photo URLs, and photo credits from iNaturalist |
| `docs/` | The flashcard web app (works offline once installed) |
| `tools/` | Scripts that rebuild the data |

## How the bird list was made

* 36 eBird hotspots covering the 12 tour stops (La Florida/KM 18, San Cipriano, Anchicayá, Atuncela, Sonso,
  Montezuma, Tinamú, Río Blanco, El Bosque, Páramo del Ruiz, Otún Quimbaya, Anaime).
* For each species and stop, the app stores the highest January bar-chart level (all years):
  **Likely** (bar 7–9), **Possible** (4–6), **Scarce** (1–3). **Rare in Jan** means the species
  is recorded there in other months but not January.
* The 149 species named in the itinerary are tagged as **Target · Day N**. Colombian endemics and
  near-endemics are tagged too.
* Days follow the **Working Itinerary** (Anaime days 4–6, Montezuma days 10–13, Sonso on day 14).
* Every bird on the guide's **tour checklist** (664 species) is tagged; the filter menu can limit cards to it.
  19 checklist birds with no eBird records at the hotspots are included for the whole trip.
* **Seen before** / **Lifer** comes from your eBird life list (`documents/ebird_world_life_list.csv`),
  matched by scientific or common name.

## Using the app

* **Filter button (top right)** chooses which cards to study: by **Day**, **Location**, or **Region**,
  by likelihood, lifers only, itinerary targets, endemics, or hiding mastered cards. You can also set the order
  (taxonomic, most likely, A–Z, shuffle) and the card front (photo→name or name→photo).
* **Study**: tap the card to flip it. Then press **Got it** (or swipe right) or **Again** (or swipe left).
  "Again" cards come back a few cards later. Three "Got it" in a row marks a bird as mastered.
* **Browse**: a photo grid of the current selection. Search looks across all trip birds.
* **Trip**: species and lifer counts for each day. Tap a day to study it. Use **Download all photos**
  before you travel so the app works without signal.

## Getting it on GrapheneOS

**Live app:** https://beargit-crawl.github.io/colombia-bird-cards/ (GitHub Pages from `docs/`, auto-updates on push)

The app is a PWA (installable web app). It needs to be served over **https** to install and work offline:

1. Host the `docs/` folder on any static host, such as GitHub Pages, Netlify, or Cloudflare Pages.
2. Open the URL in **Vanadium**, then use ⋮ → **Install app** (or **Add to Home screen**).
3. Open it, go to the **Trip** tab, and tap **Download all photos**.

To test on the PC: `python -m http.server 8765 --directory docs`, then open http://localhost:8765.

## Rebuilding

```bash
python -I tools/fetch_inat.py   # (resumable) look up iNaturalist names and download photos
python tools/fetch_checklist_extras.py   # export checklist + photos for checklist-only species
python -I tools/build_data.py   # regenerate app/data.js (re-run after updating your life list)
```

Photos © their iNaturalist photographers (Creative Commons licences, credited on each card).
