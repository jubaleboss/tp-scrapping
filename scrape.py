# scrape.py
"""
Scraper CLI pour 'Books to Scrape'
Utilisation exemple:
    python scrape.py --mode category --category Travel --max 5 --delay 0.8 --outdir outputs_test
    python scrape.py --mode all --categories Travel,Poetry --max-pages 2 --no-images
"""
import argparse
import time
import os
from urllib.parse import urljoin
from settings import BASE_URL, DEFAULT_DELAY, HEADERS, TIMEOUT
from parsers import get_category_links, get_book_links_from_category_page, get_next_page_url, parse_product_page
from utils import write_csv, download_file, sanitize_filename, ensure_dir, get_basename_from_url
from settings import OUTPUT_CSV_DIR as DEFAULT_OUTPUT_CSV_DIR, OUTPUT_IMG_DIR as DEFAULT_OUTPUT_IMG_DIR

def crawl_category(category_name,
                   first_page_url,
                   output_csv_dir,
                   output_img_dir,
                   delay=DEFAULT_DELAY,
                   max_books=None,
                   max_pages=None,
                   download_images=True):
    """
    Parcourt les pages d'une catégorie et visite chaque livre.
    - output_csv_dir / output_img_dir : dossiers de sortie
    - delay : délai entre requêtes
    - max_books : max de livres à récupérer (None = illimité)
    - max_pages : max de pages de la catégorie à visiter (None = illimité)
    - download_images : boolean
    """
    all_books = []
    page_url = first_page_url
    total_books = 0
    pages_visited = 0

    # s'assurer que les dossiers existent
    ensure_dir(output_csv_dir)
    ensure_dir(output_img_dir)

    while page_url:
        pages_visited += 1
        print(f"[{category_name}] Scraping page {pages_visited}: {page_url}")

        # Récupérer les liens de livres sur la page courante
        try:
            links = get_book_links_from_category_page(page_url)
        except Exception as e:
            print(f"Erreur lors de la récupération des liens pour {page_url}: {e}")
            break

        for link in links:
            if max_books and total_books >= max_books:
                print(f"[{category_name}] Atteint max_books: {max_books}")
                # sauvegarde partielle avant retour
                save_path = os.path.join(output_csv_dir, f"category_{sanitize_filename(category_name)}.csv")
                write_csv(all_books, save_path)
                return all_books

            print(f"  Visite ({total_books+1}): {link}")
            book = parse_product_page(link)
            all_books.append(book)
            total_books += 1

            # télécharger image si demandé
            if download_images and book.get("image_url"):
                img_dir = os.path.join(output_img_dir, sanitize_filename(category_name))
                ensure_dir(img_dir)
                base_name = get_basename_from_url(book["image_url"])
                ext = os.path.splitext(base_name)[1] or ".jpg"
                filename = (book.get("upc") or "") + "_" + book.get("slug", "book")
                filename = sanitize_filename(filename) + ext
                img_path = os.path.join(img_dir, filename)
                if not os.path.exists(img_path):
                    ok = download_file(book["image_url"], img_path, headers=HEADERS, timeout=TIMEOUT)
                    if not ok:
                        print("    ! Erreur téléchargement image:", book["image_url"])

            time.sleep(delay)

        # gérer la pagination : next page
        if max_pages and pages_visited >= max_pages:
            print(f"[{category_name}] Atteint max_pages = {max_pages}, arrêt de la pagination.")
            break

        next_page = get_next_page_url(page_url)
        if next_page:
            page_url = next_page
            time.sleep(delay)
        else:
            page_url = None

    # sauvegarde finale
    save_path = os.path.join(output_csv_dir, f"category_{sanitize_filename(category_name)}.csv")
    write_csv(all_books, save_path)
    print(f"[{category_name}] Terminé. Total livres: {len(all_books)}. CSV sauvegardé: {save_path}")
    return all_books


def parse_category_list_arg(arg_value):
    """Transforme une chaîne 'A,B,C' en liste ['A','B','C'] ou None."""
    if not arg_value:
        return None
    # split on comma and strip
    return [x.strip() for x in arg_value.split(",") if x.strip()]


def main():
    parser = argparse.ArgumentParser(description="Scraper Books to Scrape - CLI avancée")
    parser.add_argument("--mode", choices=["category", "all"], default="category",
                        help="category: scrape une catégorie ; all: scrape toutes (ou certaines via --categories)")
    parser.add_argument("--category", type=str, default=None,
                        help="Nom unique de la catégorie (ex: Travel). Utilisé en mode 'category'.")
    parser.add_argument("--categories", type=str, default=None,
                        help="Liste séparée par des virgules des catégories à scraper (ex: Travel,Poetry). Utilisé en mode 'all' ou pour filtrer.")
    parser.add_argument("--max", type=int, default=None,
                        help="Nombre maximum de livres à récupérer (utile pour tests rapides).")
    parser.add_argument("--max-pages", type=int, default=None,
                        help="Nombre maximum de pages par catégorie à visiter (utile pour tests rapides).")
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY,
                        help="Délai entre requêtes en secondes (ex: 0.6).")
    parser.add_argument("--outdir", type=str, default=None,
                        help="Dossier de sortie (ex: outputs). Si non fourni, prend la valeur des settings.")
    parser.add_argument("--no-images", dest="images", action="store_false",
                        help="Ne pas télécharger les images.")
    parser.add_argument("--max-books", type=int, default=None,
                        help="Alias pour --max (compatible avec anciennes commandes).")
    args = parser.parse_args()

    # compatibilité : prefère --max si fourni
    if args.max_books and not args.max:
        args.max = args.max_books

    # déterminer dossiers de sortie
    if args.outdir:
        base_out = args.outdir
        output_csv_dir = os.path.join(base_out, "csv")
        output_img_dir = os.path.join(base_out, "images")
    else:
        output_csv_dir = DEFAULT_OUTPUT_CSV_DIR
        output_img_dir = DEFAULT_OUTPUT_IMG_DIR

    # s'assurer que dossiers existent
    ensure_dir(output_csv_dir)
    ensure_dir(output_img_dir)

    # parse categories argument into list
    categories_filter = parse_category_list_arg(args.categories)

    if args.mode == "category":
        if not args.category:
            print("Erreur: en mode 'category' tu dois fournir --category 'NomDeCategorie' (ex: Travel).")
            print("Liste des catégories disponibles :")
            cats = get_category_links()
            for name, url in cats:
                print(" -", name)
            return

        # chercher URL de la catégorie fournie
        cats = get_category_links()
        cat_map = {name.lower(): url for name, url in cats}
        search = args.category.lower()
        if search not in cat_map:
            print(f"Catégorie '{args.category}' non trouvée. Listes disponibles:")
            for name, url in cats:
                print(" -", name)
            return

        cat_url = cat_map[search]
        crawl_category(args.category,
                       cat_url,
                       output_csv_dir=output_csv_dir,
                       output_img_dir=output_img_dir,
                       delay=args.delay,
                       max_books=args.max,
                       max_pages=args.max_pages,
                       download_images=args.images)

    else:  # mode all (ou filtré via --categories)
        cats = get_category_links()
        # si categories_filter est fourni, on garde seulement celles demandées (case-insensitive)
        if categories_filter:
            wanted = [c.lower() for c in categories_filter]
            cats = [(name, url) for name, url in cats if name.lower() in wanted]
            if not cats:
                print("Aucune catégorie correspondante trouvée pour:", categories_filter)
                return

        for name, url in cats:
            print(f"\n==== Démarrage catégorie: {name} ====")
            crawl_category(name,
                           url,
                           output_csv_dir=output_csv_dir,
                           output_img_dir=output_img_dir,
                           delay=args.delay,
                           max_books=args.max,
                           max_pages=args.max_pages,
                           download_images=args.images)
            # léger délai entre catégories pour politesse
            time.sleep(1.0)


if __name__ == "__main__":
    main()
