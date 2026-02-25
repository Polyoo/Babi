# ============================================================
#  quant.py — EV + Kelly + Bayesian
#
#  FIX: Detect unit bucket (°C atau °F), guna max temp yang betul
# ============================================================

import re
import logging
from dataclasses import dataclass
from typing import Optional
from config import MIN_EDGE, MIN_CONFIDENCE, KELLY_FRACTION, MIN_BET, MAX_BET

logger = logging.getLogger(__name__)


@dataclass
class TradeSignal:
    action: str
    bucket_label: str
    token_id: str
    market_id: str
    entry_price: float
    true_prob: float
    market_prob: float
    edge: float
    ev: float
    kelly_frac: float
    bet_size: float
    reason: str


def parse_bucket(label: str) -> tuple[Optional[float], str, str]:
    """
    Parse label bucket — return (nilai, jenis, unit).

    "10°C"           → (10.0, "exact", "C")
    "6°C or below"   → (6.0,  "below", "C")
    "14°C or higher" → (14.0, "above", "C")
    "75°F or higher" → (75.0, "above", "F")
    "between 74-75°F"→ (74.5, "exact", "F")  ← midpoint
    """
    label_lower = label.lower()

    # Detect unit
    unit = "F" if "°f" in label_lower or ("f" in label_lower and "°c" not in label_lower and re.search(r'\d+°?f', label_lower)) else "C"

    # Between range — ambil midpoint
    m = re.search(r'between\s+(-?\d+(?:\.\d+)?)\s*[-–]\s*(-?\d+(?:\.\d+)?)', label_lower)
    if m:
        lo = float(m.group(1))
        hi = float(m.group(2))
        return ((lo + hi) / 2, "exact", unit)

    # Cari nilai tunggal
    m = re.search(r'(-?\d+(?:\.\d+)?)', label)
    if not m:
        return (None, "exact", unit)

    val = float(m.group(1))

    if any(w in label_lower for w in ["below", "under", "or less"]):
        return (val, "below", unit)
    elif any(w in label_lower for w in ["higher", "above", "over", "or more"]):
        return (val, "above", unit)
    return (val, "exact", unit)


def true_probability(max_temp: float, bucket_val: float, bucket_type: str) -> float:
    """
    Kira kebarangkalian sebenar.
    max_temp dan bucket_val mesti dalam unit yang SAMA.
    """
    max_r = round(max_temp)  # Polymarket guna integer

    if bucket_type == "exact":
        diff = abs(max_r - bucket_val)
        if diff < 0.6:   return 0.90
        elif diff < 1.6: return 0.07
        else:            return 0.02

    elif bucket_type == "below":
        if max_r <= bucket_val:          return 0.90
        elif max_r <= bucket_val + 1:    return 0.08
        else:                            return 0.02

    elif bucket_type == "above":
        if max_r >= bucket_val:          return 0.90
        elif max_r >= bucket_val - 1:    return 0.08
        else:                            return 0.02

    return 0.50


def find_best_signal(buckets, station_data, bankroll: float) -> Optional[TradeSignal]:
    """
    Scan semua buckets, cari edge terbesar.
    Guna max_temp_c atau max_temp_f ikut unit bucket.
    """
    best = None
    best_edge = 0

    for bucket in buckets:
        val, btype, unit = parse_bucket(bucket.temp_label)
        if val is None:
            continue

        # Pilih suhu yang betul ikut unit bucket
        if unit == "F":
            max_temp = station_data.max_temp_f
        else:
            max_temp = station_data.max_temp_c

        prob_yes = true_probability(max_temp, val, btype)
        prob_no  = 1.0 - prob_yes

        def make_signal(action, prob, price, token_id):
            edge = prob - price
            if edge < MIN_EDGE or prob < MIN_CONFIDENCE:
                return None, 0
            b  = (1 - price) / price if price > 0 else 0
            if b <= 0:
                return None, 0
            kf = max(0.0, (prob * b - (1-prob)) / b)
            ks = kf * KELLY_FRACTION
            bet = max(MIN_BET, min(MAX_BET, bankroll * ks))
            ev  = (prob * (1-price)) - ((1-prob) * price)
            sig = TradeSignal(
                action       = action,
                bucket_label = bucket.temp_label,
                token_id     = token_id,
                market_id    = bucket.market_id,
                entry_price  = round(price, 4),
                true_prob    = prob,
                market_prob  = bucket.price_yes,
                edge         = edge,
                ev           = ev,
                kelly_frac   = round(ks, 4),
                bet_size     = round(bet, 2),
                reason       = (
                    f"MAX={max_temp:.1f}°{unit} → '{bucket.temp_label}' | "
                    f"Kita={prob*100:.0f}% Pasaran={bucket.price_yes*100:.0f}%"
                )
            )
            return sig, edge

        # BUY YES — pasaran undervalue
        if prob_yes >= MIN_CONFIDENCE and bucket.price_yes <= 0.50:
            sig, edge = make_signal("BUY_YES", prob_yes, bucket.price_yes, bucket.token_yes)
            if sig and edge > best_edge:
                best_edge = edge
                best = sig

        # BUY NO — pasaran overvalue YES
        elif prob_no >= MIN_CONFIDENCE and bucket.price_yes >= 0.50:
            no_price = bucket.price_no
            sig, edge = make_signal("BUY_NO", prob_no, no_price, bucket.token_no)
            if sig and edge > best_edge:
                best_edge = edge
                best = sig

    return best
