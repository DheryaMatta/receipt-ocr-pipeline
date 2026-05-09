# Receipt OCR Pipeline — Documentation
**Carbon Crunch Assignment**

---

## Approach

The pipeline is a 5-stage system:

### Stage 1 — Image Preprocessing (`preprocess_image`)
Raw receipt photos are cleaned before OCR runs:
| Step | Technique | Why |
|------|-----------|-----|
| Grayscale conversion | `cv2.cvtColor` | OCR works on single-channel images |
| Denoising | `fastNlMeansDenoising` | Removes camera/scan noise |
| Contrast enhancement | CLAHE | Fixes uneven lighting |
| Deskewing | `minAreaRect` + rotation | Corrects tilted receipts |
| Binarization | Otsu threshold | Sharp black/white text |

### Stage 2 — OCR (`extract_text`)
**EasyOCR** (`easyocr.Reader`) is used because:
- Returns per-word confidence scores out of the box
- Handles varied fonts well
- No external binary dependency (unlike Tesseract)

Each detected region yields: `{text, confidence, bbox}`

### Stage 3 — Field Extraction
| Field | Strategy |
|-------|----------|
| **Store name** | First non-trivial line in the top 6 lines; skip date/phone/URL lines; boost confidence if ALL CAPS |
| **Date** | Regex patterns covering `DD/MM/YYYY`, `YYYY-MM-DD`, `Jan 01 2024`, etc. |
| **Total** | Lines containing total-keywords (`total`, `amount due`, …) + rightmost price value |
| **Items** | Lines with a price but no total-keyword; price stripped to get item name |

### Stage 4 — Confidence Scoring
- **OCR-level**: EasyOCR native confidence (0–1)
- **Pattern bonus**: +0.15 for date/total when keyword/pattern is matched
- **Field flagging**: `"flagged": true` when confidence < 0.70
- **Overall receipt confidence**: mean of store, date, total confidences

### Stage 5 — Financial Summary
Aggregates across all receipts:
- Total spend
- Number of transactions
- Per-store spend breakdown

---

## Tools Used
| Tool | Purpose |
|------|---------|
| EasyOCR | Text detection + recognition |
| OpenCV | Image preprocessing |
| NumPy | Array operations |
| Python `re` | Regex-based field extraction |
| JSON | Structured output |

---

## Output Format

### Per-receipt JSON
```json
{
  "file": "receipt_01.jpg",
  "overall_confidence": 0.87,
  "store_name":   { "value": "WALMART", "confidence": 0.93, "flagged": false },
  "date":         { "value": "12/03/2024", "confidence": 0.91, "flagged": false },
  "total_amount": { "value": "45.99", "confidence": 0.96, "flagged": false },
  "items": [
    { "name": "Bread", "price": "2.49", "confidence": 0.82, "flagged": false }
  ]
}
```

### Financial Summary JSON
```json
{
  "total_spend": 123.45,
  "num_transactions": 5,
  "spend_per_store": { "WALMART": 45.99, "TARGET": 77.46 }
}
```

---

## Challenges Faced
1. **Varied layouts** — No fixed row/column structure; solved with keyword heuristics
2. **Low contrast images** — CLAHE significantly improved OCR accuracy on dark receipts
3. **Price ambiguity** — Some receipts use commas as decimal separators; handled by normalisation
4. **Total vs subtotal** — Keyword priority list ranks "grand total" > "total" > "subtotal"

---

## How to Run

# Install dependencies
pip install -r requirements.txt

# Run on a folder of receipt images
python ocr_pipeline.py /path/to/receipts/

# Output files appear in ./output/


---

## Possible Improvements
- Fine-tune a CRNN/TrOCR model on receipt-specific data for higher accuracy
- Use a layout-aware model (LayoutLM) for better field detection
- Add a spell-checker pass on item names
- Implement currency normalisation for multi-currency receipts
- Build a simple web UI with Flask/Streamlit for live demo
