# summary.py
# Takes all processed receipt results and builds a simple financial summary.

from collections import defaultdict
from datetime import datetime


def _parse_price(price_str: str) -> float:
    return float(price_str.replace(",", "."))


def build_summary(results: list[dict]) -> dict:
    """
    Loop through all receipt results and add up totals per store.

    Returns a dict with overall spend, transaction count, per-store
    breakdown, and a timestamp for when the summary was generated.
    """
    total_spend = 0.0
    spend_per_store = defaultdict(float)

    for result in results:
        store = (result["store_name"].get("value") or "Unknown").strip()
        amount_str = result["total_amount"].get("value")
        amount = _parse_price(amount_str) if amount_str else 0.0

        total_spend += amount
        spend_per_store[store] = round(spend_per_store[store] + amount, 2)

    return {
        "total_spend": round(total_spend, 2),
        "num_transactions": len(results),
        "spend_per_store": dict(spend_per_store),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }


def print_summary(summary: dict) -> None:
    """Print the summary in a readable format to the terminal."""
    sep = "=" * 50
    print(f"\n{sep}")
    print("FINANCIAL SUMMARY")
    print(sep)
    print(f"  Transactions : {summary['num_transactions']}")
    print(f"  Total spend  : ${summary['total_spend']:.2f}")
    print("  Per store    :")
    for store, amount in summary["spend_per_store"].items():
        print(f"    {store:<30} ${amount:.2f}")
    print()
