import csv
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / "backend" / ".env")
sys.path.insert(0, str(ROOT / "pipeline"))
from import_csv import import_from_dir

PROC = ROOT / "data" / "processed"
RAW_OFF = ROOT / "data" / "raw" / "official"

BLOCKED_DOMAINS = (
    "shiksha.com", "collegedunia.com", "careers360.com", "getmyuni.com", "zollege.in",
    "collegedekho.com", "jagranjosh.com", "wikipedia.org", "facebook.com", "instagram.com",
    "linkedin.com", "youtube.com", "justdial.com", "sulekha.com", "indiamart.com",
)


def is_official_domain(url: str) -> bool:
    try:
        host = urlparse(url).netloc.lower()
        if not host or any(b in host for b in BLOCKED_DOMAINS):
            return False
        return host.endswith((".ac.in", ".edu.in", ".edu", ".org", ".org.in", ".gov.in", ".in", ".com"))
    except Exception:
        return False


def main():
    rows = list(csv.DictReader(open(PROC / "colleges.csv", encoding="utf-8", newline="")))
    by_code = {r["dte_code"]: r for r in rows}

    # Clear mismatched wiki/NIRF fields from earlier run & remap cleanly
    for code in ["04116", "06145", "06822", "06289"]:
        if code in by_code:
            by_code[code]["website_url"] = ""
            by_code[code]["established_year"] = ""
            by_code[code]["cover_image_url"] = ""
            by_code[code]["description"] = ""
            by_code[code]["lat"] = ""
            by_code[code]["lon"] = ""
    if "06146" in by_code:
        by_code["06146"]["naac_grade"] = ""
    if "06272" in by_code:
        by_code["06272"]["website_url"] = ""
        by_code["06272"]["cover_image_url"] = ""
        by_code["06272"]["description"] = ""

    # Apply verified wiki remap
    wiki = json.load(open(RAW_OFF / "wiki_mh_colleges.json", encoding="utf-8"))
    wiki_remap = {
        "06006": "16006",
        "IIT_BOMBAY": "JOSAA-102",
        "VNIT_NAGPUR": "JOSAA-230",
        "IIIT_NAGPUR": "JOSAA-320",
        "IIIT_PUNE": "JOSAA-321",
        "04116": "04167",
        "06145": "06141",
        "06272": "06207",
        "06141": "06146",
        "06146": "__SKIP__",
        "06822": "__SKIP__",
        "06289": "__SKIP__",
    }
    for wk, wval in wiki.items():
        code = wiki_remap.get(wk, wk)
        if code == "__SKIP__" or code not in by_code:
            continue
        r = by_code[code]
        if wval.get("website"):
            r["website_url"] = wval["website"]
        if wval.get("inception"):
            m = re.search(r"(\d{4})", wval["inception"])
            if m:
                r["established_year"] = m.group(1)
        if wval.get("thumbnail"):
            r["cover_image_url"] = wval["thumbnail"]
        if wval.get("extract"):
            r["description"] = wval["extract"][:600]
        if wval.get("coordinates"):
            lat = wval["coordinates"].get("lat")
            lon = wval["coordinates"].get("lon")
            if lat and lon:
                r["lat"] = str(lat)
                r["lon"] = str(lon)
                r["maps_url"] = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"

    # Fix NIRF rank/band for 04167 (YCCE 151-200) & 04116 (GHRCE 201-300) & 06141 (RSCOE 151-200)
    if "04167" in by_code:
        by_code["04167"]["nirf_band"] = "151-200"
        by_code["04167"]["nirf_year"] = "2025"
    if "04116" in by_code:
        by_code["04116"]["nirf_band"] = "201-300"
        by_code["04116"]["nirf_year"] = "2025"
    if "06141" in by_code:
        by_code["06141"]["nirf_band"] = "151-200"
        by_code["06141"]["nirf_year"] = "2025"

    # Update placement 06272 -> 06207
    pl_rows = list(csv.DictReader(open(PROC / "placements.csv", encoding="utf-8", newline="")))
    for pr in pl_rows:
        if pr["college_dte_code"] == "06272":
            pr["college_dte_code"] = "06207"
            pr["source"] = "Official NIRF Disclosure (DYPIT Pimpri)"
    with open(PROC / "placements.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pl_rows[0].keys()))
        w.writeheader()
        w.writerows(pl_rows)

    # Enrich official college website URLs for top 45 colleges missing website_url using SerpAPI
    serp_key = os.getenv("SERP_API_KEY", "").strip()
    if serp_key:
        ranked = sorted(rows, key=lambda x: float(x.get("base_score") or 0), reverse=True)
        targets = [r for r in ranked[:55] if not r.get("website_url")]
        print(f"Looking up official website URLs for {len(targets)} top colleges via SerpAPI...")
        found = 0
        for r in targets:
            try:
                resp = requests.get(
                    "https://serpapi.com/search.json",
                    params={
                        "q": f'"{r["name"]}" official website',
                        "gl": "in",
                        "hl": "en",
                        "num": 5,
                        "api_key": serp_key,
                    },
                    timeout=12,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    for item in data.get("organic_results", []):
                        link = item.get("link", "")
                        if is_official_domain(link) and any(tld in urlparse(link).netloc.lower() for tld in [".ac.in", ".edu", ".org"]):
                            parsed = urlparse(link)
                            r["website_url"] = f"{parsed.scheme}://{parsed.netloc}/"
                            found += 1
                            break
            except Exception as e:
                print("SerpAPI err:", e)
                break
        print(f"Enriched {found} official website URLs")

    fieldnames = list(rows[0].keys())
    with open(PROC / "colleges.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    stats = import_from_dir(PROC)
    print("Re-imported DB:", stats)


if __name__ == "__main__":
    main()
