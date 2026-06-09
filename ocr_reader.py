# ocr_reader.py

import easyocr
import numpy as np


def run_ocr(image: np.ndarray) -> list[dict]:
 
    reader = easyocr.Reader(["en"], gpu=False)
    raw_results = reader.readtext(image)

    lines = []
    for bbox, text, confidence in raw_results:
        lines.append({
            "text": text.strip(),
            "confidence": round(float(confidence), 4),
            "bbox": bbox,
        })

    return lines
