#!/usr/bin/env python3
"""
Maphaqa Tender Radar — automated South African eTenders OCDS fetcher.
Zero external dependencies (Python 3 standard library only).
"""

import datetime as dt
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://ocds-api.etenders.gov.za/api/OCDSReleases"
ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
OUTPUT_PATH = ROOT / "docs" / "tenders.json"

CIDB_PATTERN = re.compile(r"\b(?:(\d)\s*([A-Z]{2})|([A-Z]{2})\s*(\d))\b", re.IGNORECASE)
VALID_CIDB_CLASSES = {"CE", "GB", "ME", "EP", "EB", "SB", "SH", "SK", "SL", "SO", "SQ"}


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def fetch_json(url: str, retries: int = 3, timeout: int = 45) -> dict:
    headers = {
        "Accept": "application/json",
        "User-Agent": "MaphaqaTenderRadar/1.0 (+https://github.com)",
    }
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            last_err = err
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Failed to fetch {url} after {retries} attempts: {last_err}")


def extract_cidb_grades(text: str) -> list[str]:
    found = []
    for m in CIDB_PATTERN.finditer(text):
        digit = m.group(1) or m.group(4)
        cls = (m.group(2) or m.group(3) or "").upper()
        if cls in VALID_CIDB_CLASSES:
            norm = f"{digit}{cls}"
            if norm not in found:
                found.append(norm)
    return found


def parse_iso_date(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed
    except ValueError:
        return None


def normalize_cidb_targets(grades: list[str]) -> set[str]:
    normalized = set()
    for g in grades:
        found = extract_cidb_grades(g)
        if found:
            normalized.update(found)
        else:
            normalized.add(g.upper().replace(" ", ""))
    return normalized


def collect_text(release: dict) -> tuple[str, str, str, str]:
    tender = release.get("tender") or {}
    buyer = release.get("buyer") or {}
    buyer_name = buyer.get("name") or ""

    party_texts = []
    province = ""
    for party in release.get("parties") or []:
        name = party.get("name") or ""
        addr = party.get("address") or {}
        region = addr.get("region") or ""
        locality = addr.get("locality") or ""
        if region and not province:
            province = region
        party_texts.append(" ".join(filter(None, [name, region, locality])))

    title = tender.get("title") or ""
    description = tender.get("description") or ""
    eligibility = tender.get("eligibilityCriteria") or ""
    main_cat = tender.get("mainProcurementCategory") or ""
    additional_cat = tender.get("category") or ""

    full_text = " ".join(
        filter(
            None,
            [
                title,
                description,
                eligibility,
                main_cat,
                additional_cat,
                buyer_name,
                " ".join(party_texts),
            ],
        )
    )
    region_text = " ".join(filter(None, [buyer_name, province, " ".join(party_texts), description, title]))
    return full_text, region_text, buyer_name, province


def match_release(release: dict, config: dict, now_utc: dt.datetime) -> dict | None:
    tender = release.get("tender") or {}
    status = (tender.get("status") or "").lower()
    if status in {"cancelled", "unsuccessful", "withdrawn", "complete"}:
        return None

    period = tender.get("tenderPeriod") or {}
    closing_raw = period.get("endDate")
    closing_dt = parse_iso_date(closing_raw)
    if closing_dt and closing_dt < now_utc - dt.timedelta(hours=12):
        return None

    full_text, region_text, buyer_name, province = collect_text(release)
    full_lower = full_text.lower()
    region_lower = region_text.lower()

    matched_keywords = [
        kw for kw in config.get("keywords", []) if kw.lower() in full_lower
    ]
    matched_provinces = [
        p for p in config.get("provinces", []) if p.lower() in region_lower
    ]
    matched_buyers = [
        b for b in config.get("priority_buyers", []) if b.lower() in region_lower
    ]

    # Keep tender if it matches a keyword AND (province or priority buyer),
    # OR if it is from one of the priority municipalities/SOEs with civil/works keywords.
    if not matched_keywords:
        return None
    if not (matched_provinces or matched_buyers):
        return None

    target_grades = normalize_cidb_targets(config.get("cidb_grades", []))
    cidb_found = extract_cidb_grades(full_text)
    cidb_match = any(g in target_grades for g in cidb_found)
    cidb_status = (
        "match" if cidb_match else ("other" if cidb_found else "unspecified")
    )

    documents = []
    for doc in tender.get("documents") or []:
        url = doc.get("url")
        if url:
            documents.append(
                {
                    "title": doc.get("title") or doc.get("documentType") or "Document",
                    "url": url,
                    "format": doc.get("format") or "",
                }
            )

    ocid = release.get("ocid") or ""
    tender_id = str(tender.get("id") or ocid)
    title = (tender.get("title") or "Untitled Tender").strip()
    description = (tender.get("description") or "").strip()
    if len(description) > 500:
        description = description[:497].rstrip() + "..."

    published_raw = release.get("date") or period.get("startDate") or ""
    score = (
        len(matched_keywords) * 2
        + len(matched_buyers) * 5
        + len(matched_provinces) * 2
        + (6 if cidb_match else 0)
    )

    return {
        "ocid": ocid,
        "id": tender_id,
        "title": title,
        "description": description,
        "buyer": buyer_name or (matched_buyers[0] if matched_buyers else "Unknown Buyer"),
        "province": province or (matched_provinces[0] if matched_provinces else ""),
        "status": tender.get("status") or "active",
        "published_date": published_raw,
        "closing_date": closing_raw or "",
        "matched_keywords": matched_keywords[:8],
        "matched_buyers": matched_buyers,
        "matched_provinces": matched_provinces,
        "cidb_detected": cidb_found,
        "cidb_status": cidb_status,
        "score": score,
        "documents": documents[:6],
        "source_url": f"https://ocds-api.etenders.gov.za/api/OCDSReleases/release/{urllib.parse.quote(ocid)}"
        if ocid
        else "https://www.etenders.gov.za/",
    }


def main() -> None:
    config = load_config()
    now_utc = dt.datetime.now(dt.timezone.utc)
    date_to = (now_utc + dt.timedelta(days=1)).strftime("%Y-%m-%d")
    date_from = (now_utc - dt.timedelta(days=int(config.get("lookback_days", 30)))).strftime("%Y-%m-%d")
    page_size = int(config.get("page_size", 500))
    max_pages = int(config.get("max_pages", 15))

    seen_ids: set[str] = set()
    matches: list[dict] = []
    scanned = 0

    for page in range(1, max_pages + 1):
        params = urllib.parse.urlencode(
            {
                "PageNumber": page,
                "PageSize": page_size,
                "dateFrom": date_from,
                "dateTo": date_to,
            }
        )
        url = f"{BASE_URL}?{params}"
        print(f"Fetching page {page}: {url}")
        payload = fetch_json(url)
        releases = payload.get("releases") or []
        if not releases:
            print("No more releases returned.")
            break

        scanned += len(releases)
        for release in releases:
            item = match_release(release, config, now_utc)
            if not item:
                continue
            key = item["ocid"] or item["id"]
            if key in seen_ids:
                continue
            seen_ids.add(key)
            matches.append(item)

        links = payload.get("links") or {}
        if not links.get("next") and len(releases) < page_size:
            break

    # Sort: CIDB match first, then closing date soonest first, then highest score
    def sort_key(item: dict):
        closing = parse_iso_date(item.get("closing_date"))
        closing_ts = closing.timestamp() if closing else float("inf")
        cidb_rank = 0 if item["cidb_status"] == "match" else (1 if item["cidb_status"] == "unspecified" else 2)
        return (cidb_rank, closing_ts, -item["score"])

    matches.sort(key=sort_key)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "company": config.get("company", ""),
        "generated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window_from": date_from,
        "window_to": date_to,
        "scanned_releases": scanned,
        "count": len(matches),
        "cidb_targets": config.get("cidb_grades", []),
        "provinces": config.get("provinces", []),
        "priority_buyers": config.get("priority_buyers", []),
        "tenders": matches,
    }
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Done. Scanned {scanned} releases, saved {len(matches)} matches to {OUTPUT_PATH}.")


if __name__ == "__main__":
    main()
