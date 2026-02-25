# ============================================================
#  market_scanner.py
#  Fetch weather markets guna slug pattern.
#  Setiap event ada 9 markets (satu per bucket suhu).
#  Extract station code dari resolutionSource URL.
# ============================================================

import requests
import json
import re
import logging
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime, timedelta
from config import GAMMA_API_URL, CITIES, DAYS_AHEAD

logger = logging.getLogger(__name__)


@dataclass
class Bucket:
    """Satu bucket suhu dalam market — contoh: '10°C', '6°C or below'"""
    question: str       # "Will highest temp in Seoul be 10°C on Feb 27?"
    market_id: str
    outcome_yes: str    # "Yes"
    outcome_no: str     # "No"
    token_yes: str      # token ID untuk YES
    token_no: str       # token ID untuk NO
    price_yes: float    # Harga YES sekarang
    price_no: float     # Harga NO sekarang
    temp_label: str     # "10°C", "6°C or below", "14°C or higher"


@dataclass
class WeatherEvent:
    """Satu event = satu bandar + satu hari = 9 buckets"""
    city: str           # "Seoul"
    city_slug: str      # "seoul"
    date_str: str       # "February 27"
    station_code: str   # "RKSI" — dari resolutionSource!
    wu_unit: str        # "C" atau "F"
    buckets: List[Bucket]


def extract_station(resolution_source: str) -> str:
    """
    Extract station code dari URL resolutionSource.

    URL format: .../history/daily/{country}/{city}/{STATION}
    Kena ambil segment TERAKHIR dalam URL!

    Contoh:
    .../history/daily/kr/incheon/RKSI    → RKSI  ✅
    .../history/daily/us/tx/dallas/KDAL  → KDAL  ✅
    .../history/daily/us/wa/seatac/KSEA  → KSEA  ✅
    """
    if not resolution_source:
        return ""
    # Buang query string dan trailing slash
    url = resolution_source.split("?")[0].rstrip("/")
    # Ambil segment terakhir
    station = url.split("/")[-1].upper()
    return station


def detect_unit(description: str) -> str:
    """Detect sama ada market guna Celsius atau Fahrenheit."""
    desc_lower = (description or "").lower()
    if "fahrenheit" in desc_lower or "°f" in desc_lower:
        return "F"
    return "C"


def parse_temp_label(question: str) -> str:
    """
    Extract label suhu dari soalan market.

    "Will the highest temperature in Seoul be 10°C on Feb 27?"
    → "10°C"

    "Will the highest temperature in Seoul be 6°C or below on Feb 27?"
    → "6°C or below"
    """
    # Pattern: "be {TEMP_LABEL} on"
    match = re.search(r'\bbe\s+(.+?)\s+on\s+', question, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return question


def generate_date_strings(days_ahead: int) -> List[tuple]:
    """
    Generate (slug_date, display_date) untuk hari-hari ke hadapan.

    Return: [("february-26-2026", "February 26"), ...]
    """
    dates = []
    for i in range(days_ahead + 1):
        d = datetime.now() + timedelta(days=i)
        slug_date    = d.strftime("%B-%-d-%Y").lower()   # february-26-2026
        display_date = d.strftime("%B %-d")               # February 26
        dates.append((slug_date, display_date))
    return dates


def fetch_event(city_slug: str, date_slug: str) -> Optional[dict]:
    """Fetch satu event dari Gamma API guna slug."""
    slug = f"highest-temperature-in-{city_slug}-on-{date_slug}"
    try:
        r = requests.get(
            f"{GAMMA_API_URL}/events",
            params={"slug": slug},
            timeout=10
        )
        r.raise_for_status()
        data = r.json()
        return data[0] if data else None
    except Exception as e:
        logger.debug(f"Fetch event error {slug}: {e}")
        return None


def fetch_all_weather_events() -> List[WeatherEvent]:
    """
    Fetch SEMUA weather events aktif dari Polymarket.

    Cara:
    1. Generate slug untuk setiap bandar × setiap tarikh
    2. Fetch event dari API
    3. Untuk setiap event, ambil SEMUA 9 bucket markets
    4. Extract station code dari resolutionSource
    """
    logger.info("📡 Scan Polymarket weather events...")

    date_strings = generate_date_strings(DAYS_AHEAD)
    all_events   = []

    for city_slug in CITIES:
        for date_slug, display_date in date_strings:
            event = fetch_event(city_slug, date_slug)
            if not event:
                continue

            markets = event.get("markets", [])
            if not markets:
                continue

            # Ambil station dan unit dari market pertama
            first_market  = markets[0]
            res_source    = first_market.get("resolutionSource", "")
            description   = first_market.get("description", "")
            station_code  = extract_station(res_source)
            wu_unit       = detect_unit(description)

            if not station_code:
                logger.debug(f"Skip {city_slug} — tiada station")
                continue

            # Parse semua 9 bucket markets
            buckets = []
            for m in markets:
                try:
                    prices    = json.loads(m.get("outcomePrices", "[]"))
                    outcomes  = json.loads(m.get("outcomes", "[]"))
                    token_ids = json.loads(m.get("clobTokenIds", "[]"))

                    if len(prices) < 2 or len(outcomes) < 2:
                        continue

                    price_yes = float(prices[0])
                    price_no  = float(prices[1])

                    # Skip kalau dah resolve
                    if price_yes <= 0.001 or price_yes >= 0.999:
                        continue

                    question   = m.get("question", "")
                    temp_label = parse_temp_label(question)

                    buckets.append(Bucket(
                        question   = question,
                        market_id  = m.get("id", ""),
                        outcome_yes = outcomes[0] if outcomes else "Yes",
                        outcome_no  = outcomes[1] if len(outcomes) > 1 else "No",
                        token_yes  = token_ids[0] if token_ids else "",
                        token_no   = token_ids[1] if len(token_ids) > 1 else "",
                        price_yes  = price_yes,
                        price_no   = price_no,
                        temp_label = temp_label
                    ))

                except Exception as e:
                    logger.debug(f"Parse bucket error: {e}")
                    continue

            if not buckets:
                continue

            city_display = city_slug.replace("-", " ").title()
            we = WeatherEvent(
                city        = city_display,
                city_slug   = city_slug,
                date_str    = display_date,
                station_code = station_code,
                wu_unit     = wu_unit,
                buckets     = buckets
            )
            all_events.append(we)

            logger.info(
                f"  ✅ {city_display} {display_date} | "
                f"Station: {station_code} | "
                f"{len(buckets)} buckets"
            )

    logger.info(
        f"\n📊 {len(all_events)} events aktif | "
        f"{sum(len(e.buckets) for e in all_events)} buckets jumlah"
    )
    return all_events
