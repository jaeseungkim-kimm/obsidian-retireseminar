#!/usr/bin/env python3
"""
OpenAlex에서 gearbox/gear design 관련 논문 1000편을 검색하여 CSV로 저장하는 스크립트.

사용법:
    python3 fetch_openalex.py

필요사항:
    - Python 3.7+
    - 인터넷 접속 (api.openalex.org)
    - OpenAlex API key (스크립트 내 API_KEY 변수에 설정)
"""

import urllib.request
import urllib.parse
import json
import csv
import time
import sys
import os

API_KEY = os.environ.get("OPENALEX_API_KEY", "")
TARGET_COUNT = 1000
OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "openalex_gearbox_papers.csv")


def fetch_page(search_term, page, per_page=200):
    """Fetch a single page of results from OpenAlex API."""
    base_url = "https://api.openalex.org/works"
    params = {
        "filter": f"title.search:{search_term}",
        "per_page": str(per_page),
        "page": str(page),
        "sort": "cited_by_count:desc",
    }
    if API_KEY:
        params["api_key"] = API_KEY
    else:
        params["mailto"] = "research@example.com"

    url = f"{base_url}?{urllib.parse.urlencode(params)}"

    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Python/Research"})
            with urllib.request.urlopen(req, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as e:
            print(f"  Attempt {attempt+1} failed: {e}", file=sys.stderr)
            if attempt < 4:
                time.sleep(2 ** attempt)
    return None


def extract_paper_info(work):
    """Extract relevant fields from an OpenAlex work object."""
    title = work.get("title", "N/A") or "N/A"

    authorships = work.get("authorships", [])
    authors = [a.get("author", {}).get("display_name", "") for a in authorships]
    authors_str = "; ".join(a for a in authors if a) or "N/A"

    primary_location = work.get("primary_location") or {}
    source = primary_location.get("source") or {}
    journal = source.get("display_name", "N/A") or "N/A"

    year = work.get("publication_year", "N/A") or "N/A"

    biblio = work.get("biblio") or {}
    first_page = biblio.get("first_page", "")
    last_page = biblio.get("last_page", "")
    if first_page and last_page:
        try:
            page_count = int(last_page) - int(first_page) + 1
            pages = f"{first_page}-{last_page} ({page_count}p)"
        except ValueError:
            pages = f"{first_page}-{last_page}"
    elif first_page:
        pages = str(first_page)
    else:
        pages = "N/A"

    return {
        "title": title,
        "authors": authors_str,
        "journal": journal,
        "year": year,
        "pages": pages,
        "cited_by_count": work.get("cited_by_count", 0),
        "doi": work.get("doi", "N/A") or "N/A",
    }


def main():
    if API_KEY:
        print(f"Using API key: {API_KEY[:6]}...")
    else:
        print("No API key set. Using polite pool (set OPENALEX_API_KEY env var for faster access).")

    all_papers = []
    seen_ids = set()

    for term in ["gearbox", "gear design"]:
        print(f"\nSearching for '{term}'...")
        page = 1

        while True:
            print(f"  Fetching page {page}...")
            data = fetch_page(term, page)

            if data is None:
                print(f"  Failed to fetch page {page}, stopping for '{term}'")
                break

            meta = data.get("meta", {})
            total_count = meta.get("count", 0)
            results = data.get("results", [])

            if page == 1:
                print(f"  Total available: {total_count}")

            if not results:
                break

            for work in results:
                work_id = work.get("id", "")
                if work_id not in seen_ids:
                    seen_ids.add(work_id)
                    all_papers.append(extract_paper_info(work))

            print(f"  Got {len(results)} results, total unique so far: {len(all_papers)}")

            if len(all_papers) >= TARGET_COUNT:
                print("  Reached target count!")
                break

            if page * 200 >= min(total_count, 10000):
                break

            page += 1
            time.sleep(0.1)

        if len(all_papers) >= TARGET_COUNT:
            break

    # Sort by citation count and limit to target
    all_papers.sort(key=lambda x: x["cited_by_count"], reverse=True)
    all_papers = all_papers[:TARGET_COUNT]

    # Write CSV
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["No", "Title", "Authors", "Journal", "Year", "Pages", "Cited_By_Count", "DOI"])
        for i, p in enumerate(all_papers, 1):
            writer.writerow([i, p["title"], p["authors"], p["journal"], p["year"], p["pages"], p["cited_by_count"], p["doi"]])

    print(f"\nDone! Saved {len(all_papers)} papers to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
