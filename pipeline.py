import json
import os
from pathlib import Path

from config import SUPPORTED_EXTENSIONS
from field_extractors import extract_date, extract_items, extract_store_name, extract_total
from image_processing import load_and_preprocess
from ocr_reader import run_ocr
from summary import build_summary, print_summary



def process_receipt(image_path: str) -> dict:
    """
 
        1. Pre-process the image (denoise, deskew, binarise)
        2. Run OCR to get text lines with confidence scores
        3. Extract store name, date, total, and individual items
        4. Compute an overall confidence score for this receipt
    """
    print(f"  Processing: {os.path.basename(image_path)}")

    image = load_and_preprocess(image_path)
    lines = run_ocr(image)

    store = extract_store_name(lines)
    date = extract_date(lines)
    total = extract_total(lines)
    items = extract_items(lines)

  
    field_confidences = [store["confidence"], date["confidence"], total["confidence"]]
    overall_confidence = round(sum(field_confidences) / len(field_confidences), 4)

    return {
        "file": os.path.basename(image_path),
        "overall_confidence": overall_confidence,
        "store_name": store,
        "date": date,
        "total_amount": total,
        "items": items,
        "raw_text": " | ".join(line["text"] for line in lines),
    }



def _find_images(folder: str) -> list[str]:
    
    return sorted(
        str(p)
        for p in Path(folder).iterdir()
        if p.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def _save_json(data: dict, path: str) -> None:
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def _process_all(image_paths: list[str], output_folder: str) -> list[dict]:

    all_results = []

    for path in image_paths:
        try:
            result = process_receipt(path)
            all_results.append(result)

            out_path = os.path.join(output_folder, f"{Path(path).stem}.json")
            _save_json(result, out_path)
            print(f"  Saved  → {out_path}")

        except Exception as err:
            print(f"  [ERROR] {path}: {err}")

    return all_results


def run(input_folder: str, output_folder: str = "output") -> None:
   
    os.makedirs(output_folder, exist_ok=True)

    image_paths = _find_images(input_folder)
    if not image_paths:
        print(f"No images found in '{input_folder}'. Supported types: {SUPPORTED_EXTENSIONS}")
        return

    print(f"\n{'=' * 50}")
    print(f"Found {len(image_paths)} receipt image(s)")
    print(f"{'=' * 50}\n")

    all_results = _process_all(image_paths, output_folder)
    summary = build_summary(all_results)

    _save_json({"receipts": all_results, "summary": summary},
               os.path.join(output_folder, "all_receipts.json"))

    _save_json(summary,
               os.path.join(output_folder, "financial_summary.json"))

    print_summary(summary)
    print(f"  All outputs saved to → '{output_folder}/'")


if __name__ == "__main__":
    run("reciepts")
