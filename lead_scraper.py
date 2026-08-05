"""
Business Lead Scraper
---------------------
Give it a niche + a city, get a clean spreadsheet of real businesses:
name, category, address, phone, website, email-from-website-guess.

Data source: OpenStreetMap (Nominatim + Overpass API).
100% free, no API key, legal to use. Be polite: don't hammer it.

Usage:
    python lead_scraper.py
    (it will ask you for the niche and city)

    or:
    python lead_scraper.py "dentists" "Milano"
"""

import csv
import sys
import time
import requests

NOMINATIM = "https://nominatim.openstreetmap.org/search"
OVERPASS = "https://overpass-api.de/api/interpreter"
HEADERS = {"User-Agent": "lead-scraper-portfolio/1.0 (learning project)"}

# Map common niches -> the OSM tags that actually hold those businesses.
# If a niche isn't here, we fall back to searching business names.
NICHE_TAGS = {
    "dentist": ['"amenity"="dentist"', '"healthcare"="dentist"'],
    "doctor": ['"amenity"="doctors"', '"healthcare"="doctor"'],
    "pharmacy": ['"amenity"="pharmacy"'],
    "restaurant": ['"amenity"="restaurant"'],
    "cafe": ['"amenity"="cafe"'],
    "coffee": ['"amenity"="cafe"'],
    "bar": ['"amenity"="bar"', '"amenity"="pub"'],
    "hotel": ['"tourism"="hotel"'],
    "gym": ['"leisure"="fitness_centre"', '"sport"="fitness"'],
    "fitness": ['"leisure"="fitness_centre"'],
    "lawyer": ['"office"="lawyer"'],
    "accountant": ['"office"="accountant"'],
    "real estate": ['"office"="estate_agent"'],
    "estate agent": ['"office"="estate_agent"'],
    "hairdresser": ['"shop"="hairdresser"'],
    "salon": ['"shop"="hairdresser"', '"shop"="beauty"'],
    "beauty": ['"shop"="beauty"'],
    "bakery": ['"shop"="bakery"'],
    "supermarket": ['"shop"="supermarket"'],
    "car repair": ['"shop"="car_repair"'],
    "mechanic": ['"shop"="car_repair"'],
    "car dealer": ['"shop"="car"'],
    "clothing": ['"shop"="clothes"'],
    "florist": ['"shop"="florist"'],
    "bank": ['"amenity"="bank"'],
    "dental clinic": ['"amenity"="dentist"', '"healthcare"="dentist"'],
    "veterinary": ['"amenity"="veterinary"'],
    "vet": ['"amenity"="veterinary"'],
    "marketing agency": ['"office"="advertising_agency"', '"office"="marketing"'],
    "agency": ['"office"="advertising_agency"', '"office"="marketing"', '"office"="company"'],
}


def geocode_city(city):
    """Turn a city name into a bounding box using Nominatim."""
    params = {"q": city, "format": "json", "limit": 1}
    r = requests.get(NOMINATIM, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    results = r.json()
    if not results:
        return None
    box = results[0]["boundingbox"]  # [south, north, west, east]
    south, north, west, east = box
    return float(south), float(west), float(north), float(east)


def build_query(niche, bbox):
    """Build an Overpass query for the niche inside the bounding box."""
    south, west, north, east = bbox
    area = f"({south},{west},{north},{east})"
    key = niche.lower().strip()

    if key in NICHE_TAGS:
        filters = NICHE_TAGS[key]
        parts = []
        for f in filters:
            parts.append(f"  nwr[{f}]{area};")
        body = "\n".join(parts)
    else:
        # Fallback: search any business whose name contains the niche word.
        safe = key.replace('"', "")
        body = (
            f'  nwr["name"~"{safe}",i]["shop"]{area};\n'
            f'  nwr["name"~"{safe}",i]["amenity"]{area};\n'
            f'  nwr["name"~"{safe}",i]["office"]{area};'
        )

    return f"[out:json][timeout:60];\n(\n{body}\n);\nout center tags;"


def parse_elements(elements):
    """Pull the useful fields out of each OSM element, deduped by name+street."""
    seen = set()
    leads = []
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name")
        if not name:
            continue

        street = tags.get("addr:street", "")
        number = tags.get("addr:housenumber", "")
        city = tags.get("addr:city", "")
        postcode = tags.get("addr:postcode", "")
        address = " ".join(p for p in [number, street, postcode, city] if p).strip()

        phone = tags.get("phone") or tags.get("contact:phone", "")
        website = tags.get("website") or tags.get("contact:website", "")
        email = tags.get("email") or tags.get("contact:email", "")
        category = (
            tags.get("amenity")
            or tags.get("shop")
            or tags.get("office")
            or tags.get("healthcare")
            or tags.get("tourism")
            or ""
        )

        dedupe_key = (name.lower(), street.lower())
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)

        leads.append({
            "Name": name,
            "Category": category,
            "Address": address,
            "Phone": phone,
            "Website": website,
            "Email": email,
        })
    return leads


def scrape(niche, city):
    print(f"\n  Looking up '{city}'...")
    bbox = geocode_city(city)
    if not bbox:
        print(f"  Could not find the city '{city}'. Try a bigger/closer city name.")
        return []

    print(f"  Found it. Searching for '{niche}' businesses... (this can take ~10-30s)")
    query = build_query(niche, bbox)
    time.sleep(1)  # be polite to the free API

    r = requests.post(OVERPASS, data={"data": query}, headers=HEADERS, timeout=120)
    r.raise_for_status()
    elements = r.json().get("elements", [])
    leads = parse_elements(elements)
    return leads


def save_csv(leads, niche, city):
    safe = f"{niche}_{city}".lower().replace(" ", "_").replace("/", "_")
    filename = f"leads_{safe}.csv"
    fields = ["Name", "Category", "Address", "Phone", "Website", "Email"]
    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(leads)
    return filename


def main():
    print("=" * 50)
    print("   BUSINESS LEAD SCRAPER")
    print("=" * 50)

    if len(sys.argv) >= 3:
        niche, city = sys.argv[1], sys.argv[2]
    else:
        niche = input("\n  What kind of business? (e.g. dentists): ").strip()
        city = input("  In which city? (e.g. Milano): ").strip()

    if not niche or not city:
        print("  Need both a niche and a city. Try again.")
        return

    leads = scrape(niche, city)

    if not leads:
        print("\n  No leads found. Try a more common niche word, or a bigger city.")
        return

    filename = save_csv(leads, niche, city)
    with_phone = sum(1 for l in leads if l["Phone"])
    with_site = sum(1 for l in leads if l["Website"])

    print("\n" + "=" * 50)
    print(f"  DONE. Found {len(leads)} leads.")
    print(f"    - {with_phone} have a phone number")
    print(f"    - {with_site} have a website")
    print(f"  Saved to: {filename}")
    print("  (double-click it to open in Excel)")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
