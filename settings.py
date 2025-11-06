# settings.py
BASE_URL = "https://books.toscrape.com/"
# On utilisera des URLs complètes construites avec urljoin
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}
OUTPUT_CSV_DIR = "outputs/csv"
OUTPUT_IMG_DIR = "outputs/images"
DEFAULT_DELAY = 0.6  # secondes entre requêtes
TIMEOUT = 10  # timeout requests
