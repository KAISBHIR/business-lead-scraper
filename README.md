# Business Lead Scraper

A Python tool that finds businesses by niche and city, then turns the raw data into a client-ready Excel report — not just a CSV dump.

Give it a niche (e.g. "dentist") and a city (e.g. "Milano"), and it returns every matching business from OpenStreetMap: name, category, address, phone, website, email. A second script formats that into a polished spreadsheet with an auto-flagged "Opportunity" column that highlights businesses with a phone number but no website — a ready-made prospect list, not just contact data.

## Why this exists

Anyone can scrape a list of names. The useful part is turning raw data into a **decision** — which businesses are worth contacting, and why. That's what the report generator adds on top of the raw scrape.

## Pipeline

```
lead_scraper.py  "dentist" "Milano"
        │  queries OpenStreetMap (Nominatim geocoding + Overpass API)
        │  dedupes, extracts name/category/address/phone/website/email
        ▼
   leads_dentist_milano.csv
        │
make_report.py  leads_dentist_milano.csv
        │  styled Excel: colored headers, clickable website links,
        │  frozen header row, auto-filter, summary sheet
        ▼
   leads_dentist_milano_REPORT.xlsx
```

## Example output

`leads_dentist_milano.csv` / `leads_dentist_milano_REPORT.xlsx` — a real run: 104 dentists in Milano, 43 with a phone number, 16 auto-flagged as "HOT" (has a phone, no website — a clear prospect for web design or digital marketing outreach).

## Usage

```
pip install -r requirements.txt
python lead_scraper.py "restaurant" "Lisbon"
python make_report.py leads_restaurant_lisbon.csv
```

Or run `lead_scraper.py` with no arguments and it will prompt for a niche and city.

## Notes

- Data source: [OpenStreetMap](https://www.openstreetmap.org/copyright) via the free Nominatim and Overpass APIs — no API key required, no scraping of sites that disallow it.
- The niche-to-tag mapping (`NICHE_TAGS` in `lead_scraper.py`) covers ~25 common business types out of the box, with a fallback name-search for anything else.
- Built as a demonstration of a full small-data pipeline: fetch → clean/dedupe → enrich → deliver in a business-usable format.

## Stack

Python, `requests`, `openpyxl`
