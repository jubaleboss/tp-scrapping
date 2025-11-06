# parsers.py
import requests
from parsel import Selector
from urllib.parse import urljoin
from settings import BASE_URL, HEADERS, TIMEOUT
from utils import sanitize_filename

def get_category_links(homepage_url=BASE_URL):
    """
    Récupère la liste de catégories depuis la page d'accueil.
    Retour : list of tuples (category_name, category_url)
    """
    resp = requests.get(homepage_url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    sel = Selector(text=resp.text)
    cats = []
    for li in sel.css("div.side_categories ul li ul li a"):
        name = li.css("::text").get().strip()
        href = li.css("::attr(href)").get()
        full = urljoin(homepage_url, href)
        cats.append((name, full))
    return cats

def get_book_links_from_category_page(category_page_url):
    """Retourne tous les URLs absolus des livres sur une page de catégorie."""
    resp = requests.get(category_page_url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    sel = Selector(text=resp.text)
    hrefs = sel.css("article.product_pod h3 a::attr(href)").getall()
    # urljoin s'occupera des ../../../
    return [urljoin(category_page_url, h) for h in hrefs if h]

def get_next_page_url(category_page_url):
    """Retourne l'URL absolue de la page suivante dans la pagination, ou None."""
    resp = requests.get(category_page_url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    sel = Selector(text=resp.text)
    next_rel = sel.css("li.next a::attr(href)").get()
    if next_rel:
        return urljoin(category_page_url, next_rel)
    return None

def parse_product_page(product_url):
    """
    Parse la page produit et retourne un dict avec les champs demandés :
    title, price, stock, rating, upc, image_url, category, url, description
    """
    resp = requests.get(product_url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    sel = Selector(text=resp.text)

    title = sel.css("div.product_main h1::text").get()
    price = sel.css("p.price_color::text").get()
    # nettoyage price si présence de caractères bizarres
    if price:
        price = price.replace("Â", "").strip()

    # Stock - join + strip
    stock_raw = sel.css("p.instock.availability::text").getall()
    stock = "".join([s.strip() for s in stock_raw]).strip() or None

    # rating -> la classe p.star-rating contient le mot 'One Two Three..' en class
    rating_class = sel.css("p.star-rating::attr(class)").get()
    rating = None
    if rating_class:
        # ex: "star-rating Three" -> on prend le 2e mot
        parts = rating_class.split()
        if len(parts) > 1:
            rating = parts[1]

    # UPC et autres infos dans le tableau produit
    upc = sel.css("table.table.table-striped tr:nth-child(1) td::text").get()
    # description (p après #product_description)
    description = sel.css("#product_description + p::text").get()
    # image relative -> absolue
    img_rel = sel.css("div.item.active img::attr(src), div.product_gallery img::attr(src)").get()
    image_url = urljoin(product_url, img_rel) if img_rel else None

    # category from breadcrumbs
    crumbs = sel.css("ul.breadcrumb li a::text").getall()
    category = crumbs[-1].strip() if crumbs else None

    # slug for filename
    slug = sanitize_filename(title) if title else "book"

    return {
        "url": product_url,
        "title": title,
        "price": price,
        "stock": stock,
        "rating": rating,
        "upc": upc,
        "description": description,
        "image_url": image_url,
        "category": category,
        "slug": slug
    }
