# config.py


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}


DATE_PATTERNS = [
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b",
    r"\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b",
    r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{2,4})\b",
    r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{2,4})\b",
]


PRICE_PATTERN = r"[$£€₹]?\s*(\d{1,6}[.,]\d{2})"


TOTAL_KEYWORDS = {
    "total", "grand total", "amount due", "balance due",
    "net amount", "subtotal", "sum", "to pay"
}


STORE_SKIP_KEYWORDS = {
    "receipt", "invoice", "tax", "vat", "date", "time",
    "cashier", "tel", "phone", "www", "http", "thank"
}


CONF_BOOST_DATE = 0.15
CONF_BOOST_TOTAL_KEYWORD = 0.15
CONF_BOOST_ITEM = 0.05
CONF_BOOST_STORE_UPPERCASE = 0.10


LOW_CONFIDENCE_THRESHOLD = 0.70
