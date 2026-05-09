import cv2
import numpy as np
import json
import os
import re
from pathlib import Path
from datetime import datetime
import easyocr

def preprocess_image(image_path:str) -> np.ndarray:
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {image_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    denoised = cv2.fastNlMeansDenoising(gray, h=10)

   
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    contrast = clahe.apply(denoised)

    
    deskewed = deskew(contrast)

   
    _, binary = cv2.threshold(deskewed, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    return binary
    


def deskew(image: np.ndarray) -> np.ndarray:

    coordinate = np.column_stack(np.where(image > 0))
    if len(coordinate) == 0:
        return image
    angle = cv2.minAreaRect(coordinate)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    if abs(angle) < 0.5:          # skip tiny corrections
        return image
    h, w = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return rotated


def extract_text(image: np.ndarray) -> list[dict]:

    reader = easyocr.Reader(['en'], gpu=False)
    results = reader.readtext(image)
    lines = []
    for (bbox, text, conf) in results:
        lines.append({
            "text": text.strip(),
            "confidence": round(float(conf), 4),
            "bbox": bbox
        })
    return lines



DATE_PATTERNS = [
    r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b',
    r'\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b',
    r'\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{2,4})\b',
    r'\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{2,4})\b',
]


PRICE_PATTERN = r'[$£€₹]?\s*(\d{1,6}[.,]\d{2})'

TOTAL_KEYWORDS = ['total', 'grand total', 'amount due', 'balance due','net amount', 'subtotal', 'sum', 'to pay']

SKIP_KEYWORDS = ['receipt', 'invoice', 'tax', 'vat', 'date', 'time','cashier', 'tel', 'phone', 'www', 'http', 'thank']

def avg_conf(lines: list[dict], idxs: list[int]) -> float:
    confs = [lines[i]["confidence"] for i in idxs if 0 <= i < len(lines)]
    return round(sum(confs) / len(confs), 4) if confs else 0.0

def extract_store_name(lines: list[dict]) -> dict:

    for line in lines[:6]:
        text = line["text"].strip()

        if len(text) < 3:
            continue

        if any(word in text.lower() for word in SKIP_KEYWORDS):
            continue

        if re.search(r'\d{3,}', text):
            continue

        conf = line["confidence"]

        if text.isupper():
            conf = min(1.0, conf + 0.1)

        return {
            "value": text,
            "confidence": round(conf,4),
            "flagged": conf < 0.7
        }

    return {
        "value": None,
        "confidence": 0.0,
        "flagged": True
    }

def extract_date(lines: list[dict]) -> dict:
    for line in lines:
        text = line["text"]
        for pattern in DATE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                raw_conf = line["confidence"]
                
                conf = round(min(1.0, raw_conf + 0.15), 4)
                return {"value": match.group(1), "confidence": conf,
                        "flagged": conf < 0.7}
    return {"value": None, "confidence": 0.0, "flagged": True}


def extract_items(lines: list[dict]) -> list[dict]:
   
    items = []
    for line in lines:
        text = line["text"]
        prices = re.findall(PRICE_PATTERN, text)
        if not prices:
            continue
        price = prices[-1]
       
        name = re.sub(PRICE_PATTERN, '', text).strip(' -|:')
        name = re.sub(r'[$£€₹]', '', name).strip()
        if len(name) < 2:
            continue
      
        if any(kw in name.lower() for kw in TOTAL_KEYWORDS):
            continue
        conf = round(min(1.0, line["confidence"] + 0.05), 4)
        items.append({
            "name": name,
            "price": price,
            "confidence": conf,
            "flagged": conf < 0.7
        })
    return items


def extract_total(lines: list[dict]) -> dict:

    candidates = []
    for line in lines:
        text_lower = line["text"].lower()
        has_keyword = any(kw in text_lower for kw in TOTAL_KEYWORDS)
        prices = re.findall(PRICE_PATTERN, line["text"])
        if prices:
            price_val = prices[-1]          
            base_conf = line["confidence"]
            bonus = 0.15 if has_keyword else 0.0
            conf = round(min(1.0, base_conf + bonus), 4)
            candidates.append({"value": price_val, "confidence": conf,"has_keyword": has_keyword})

    if not candidates:
        return {"value": None, "confidence": 0.0, "flagged": True}


    keyword_cands = [c for c in candidates if c["has_keyword"]]
    pool = keyword_cands if keyword_cands else candidates

    def price_float(s):
        try:
            return float(s.replace(',', '.'))
        except ValueError:
            return 0.0

    best = max(pool, key=lambda c: price_float(c["value"]))
    best["flagged"] = best["confidence"] < 0.7
    return best

def process_receipt(image_path: str) -> dict:
    print(f"  Processing: {os.path.basename(image_path)}")

  
    processed = preprocess_image(image_path)


    lines = extract_text(processed)
    raw_text = " | ".join(l["text"] for l in lines)


    store    = extract_store_name(lines)
    date     = extract_date(lines)
    total    = extract_total(lines)
    items    = extract_items(lines)


    field_confs = [store["confidence"], date["confidence"], total["confidence"]]
    overall_conf = round(sum(field_confs) / len(field_confs), 4)

    return {
        "file": os.path.basename(image_path),
        "overall_confidence": overall_conf,
        "store_name":   store,
        "date":         date,
        "total_amount": total,
        "items":        items,
        "raw_text":     raw_text,
    }

def build_summary(results: list[dict]) -> dict:
    total_spend = 0.0
    per_store: dict[str, float] = {}
    num_transactions = len(results)

    for r in results:
        store_val = (r["store_name"].get("value") or "Unknown").strip()
        amount_str = r["total_amount"].get("value")
        amount = 0.0
        if amount_str:
            try:
                amount = float(amount_str.replace(',', '.'))
            except ValueError:
                pass
        total_spend += amount
        per_store[store_val] = round(per_store.get(store_val, 0.0) + amount, 2)

    return {
        "total_spend":       round(total_spend, 2),
        "num_transactions":  num_transactions,
        "spend_per_store":   per_store,
        "generated_at":      datetime.now().isoformat(timespec="seconds"),
    }

SUPPORTED_EXT = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp'}

def run_pipeline(input_folder: str, output_folder: str = "output"):
    os.makedirs(output_folder, exist_ok=True)

    image_paths = [
        str(p) for p in Path(input_folder).iterdir()
        if p.suffix.lower() in SUPPORTED_EXT
    ]

    if not image_paths:
        print(f"No images found in '{input_folder}'. Supported: {SUPPORTED_EXT}")
        return

    print(f"\n{'='*50}")
    print(f"Found {len(image_paths)} receipt image(s)")
    print(f"{'='*50}\n")

    all_results = []

    for path in sorted(image_paths):
        try:
            result = process_receipt(path)
            all_results.append(result)

            stem = Path(path).stem
            out_path = os.path.join(output_folder, f"{stem}.json")
            with open(out_path, "w") as f:
                json.dump(result, f, indent=2)
            print(f"Saved  {out_path}")

        except Exception as e:
            print(f" Error processing {path}: {e}")

    summary = build_summary(all_results)

    combined = {"receipts": all_results, "summary": summary}
    combined_path = os.path.join(output_folder, "all_receipts.json")
    with open(combined_path, "w") as f:
        json.dump(combined, f, indent=2)

    summary_path = os.path.join(output_folder, "financial_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n{'='*50}")
    print("FINANCIAL SUMMARY")
    print(f"{'='*50}")
    print(f"  Total transactions : {summary['num_transactions']}")
    print(f"  Total spend        : ${summary['total_spend']:.2f}")
    print(f"  Spend per store    :")
    for store, amt in summary["spend_per_store"].items():
        print(f"    {store:<30} ${amt:.2f}")
    print(f"\n  Outputs saved to → '{output_folder}/'")

if __name__ == "__main__":
    run_pipeline("reciepts")