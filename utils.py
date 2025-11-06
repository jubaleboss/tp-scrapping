# utils.py
import os
import re
import requests
from pathlib import Path
from urllib.parse import urlparse

def ensure_dir(path):
    """Crée le dossier si n'existe pas."""
    Path(path).mkdir(parents=True, exist_ok=True)

def write_csv(data_list, filepath):
    """Sauvegarde une liste de dicts en CSV via pandas (si pandas installé)."""
    try:
        import pandas as pd
        ensure_dir(os.path.dirname(filepath))
        df = pd.DataFrame(data_list)
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
    except Exception as e:
        # fallback simple
        import csv
        ensure_dir(os.path.dirname(filepath))
        if len(data_list) == 0:
            return
        keys = list(data_list[0].keys())
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            for row in data_list:
                writer.writerow(row)

def sanitize_filename(s):
    """Crée un slug basique pour nom de fichier (letters, digits, -, _)."""
    s = s.lower().strip()
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"[^a-z0-9\-_.]", "", s)
    s = re.sub(r"-{2,}", "-", s)
    return s[:200]

def download_file(url, dest_path, headers=None, timeout=10):
    """Télécharge un fichier (image) et l'enregistre si la requête réussit."""
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        ensure_dir(os.path.dirname(dest_path))
        with open(dest_path, "wb") as f:
            f.write(resp.content)
        return True
    except Exception as e:
        # print("Download failed for", url, e)
        return False

def get_basename_from_url(url):
    """Retourne le basename d'une URL (utile pour nommer image si pas d'UPC)."""
    try:
        parsed = urlparse(url)
        return os.path.basename(parsed.path)
    except:
        return "file"
