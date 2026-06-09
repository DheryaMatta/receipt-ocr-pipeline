# field_extractors.py

import re

from config import (
    CONF_BOOST_DATE,
    CONF_BOOST_ITEM,
    CONF_BOOST_STORE_UPPERCASE,
    CONF_BOOST_TOTAL_KEYWORD,
    DATE_PATTERNS,
    LOW_CONFIDENCE_THRESHOLD,
    PRICE_PATTERN,
    STORE_SKIP_KEYWORDS,
    TOTAL_KEYWORDS,
)


def _boost(confidence: float, amount: float) -> float:
    """Add a small bonus to confidence, but never go above 1.0."""
    return round(min(1.0, confidence + amount), 4)


def _is_low_confidence(confidence: float) -> bool:
    return confidence < LOW_CONFIDENCE_THRESHOLD


def _parse_price(price_str: str) -> float:
    """Turn '12,99' or '12.99' into the float 12.99."""
    return float(price_str.replace(",", "."))


def _make_result(value, confidence: float) -> dict:
    """Wrap a value and its confidence into a standard result dict."""
    return {
        "value": value,
        "confidence": confidence,
        "flagged": _is_low_confidence(confidence),
    }


def extract_store_name(lines: list[dict]) -> dict:
    """
    Try to find the store name in the first few lines of the receipt

    Skips lines that are too short, contain non-name keywords (like 'tax'
    or 'date'), or are just phone numbers / IDs
    """
    for line in lines[:6]:
        text = line["text"].strip()
        text_lower = text.lower()

        if len(text) < 3:
            continue
        if any(kw in text_lower for kw in STORE_SKIP_KEYWORDS):
            continue
        if re.search(r"\d{3,}", text):  
            continue

        confidence = line["confidence"]
        if text.isupper():
            confidence = _boost(confidence, CONF_BOOST_STORE_UPPERCASE)

        return _make_result(text, confidence)

    return _make_result(None, 0.0)



def extract_date(lines: list[dict]) -> dict:
    """
    Search every line for something that looks like a date
    Returns the first match found
    """
    for line in lines:
        for pattern in DATE_PATTERNS:
            match = re.search(pattern, line["text"], re.IGNORECASE)
            if match:
                confidence = _boost(line["confidence"], CONF_BOOST_DATE)
                return _make_result(match.group(1), confidence)

    return _make_result(None, 0.0)


# ---------------------------------------------------------------------------
# Line items
# ---------------------------------------------------------------------------

def extract_items(lines: list[dict]) -> list[dict]:
    """
    Find individual purchased items by looking for lines that contain a price
    but are not a total/subtotal line
    """
    items = []

    for line in lines:
        prices = re.findall(PRICE_PATTERN, line["text"])
        if not prices:
            continue

       
        price = prices[-1]

        
        name = re.sub(PRICE_PATTERN, "", line["text"])
        name = re.sub(r"[$£€₹]", "", name).strip(" -|:")

        if len(name) < 2:
            continue
        if any(kw in name.lower() for kw in TOTAL_KEYWORDS):
            continue

        confidence = _boost(line["confidence"], CONF_BOOST_ITEM)
        items.append({
            "name": name,
            "price": price,
            "confidence": confidence,
            "flagged": _is_low_confidence(confidence),
        })

    return items



def extract_total(lines: list[dict]) -> dict:
    """
    Find the receipt total

    Lines with a total-related keyword (like 'total' or 'amount due') are
    preferred. Among those, the highest numeric value wins

    """
    candidates = []

    for line in lines:
        prices = re.findall(PRICE_PATTERN, line["text"])
        if not prices:
            continue

        has_keyword = any(kw in line["text"].lower() for kw in TOTAL_KEYWORDS)
        boost_amount = CONF_BOOST_TOTAL_KEYWORD if has_keyword else 0.0
        confidence = _boost(line["confidence"], boost_amount)

        candidates.append({
            "value": prices[-1],
            "confidence": confidence,
            "has_keyword": has_keyword,
        })

    if not candidates:
        return _make_result(None, 0.0)


    keyword_candidates = [c for c in candidates if c["has_keyword"]]
    pool = keyword_candidates if keyword_candidates else candidates

    best = max(pool, key=lambda c: _parse_price(c["value"]))
    return _make_result(best["value"], best["confidence"])
