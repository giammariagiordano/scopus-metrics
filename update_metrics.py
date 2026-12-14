#!/usr/bin/env python3
"""Aggiorna citazioni e h-index Scopus in metrics.tex.

Prima volta:   python3 update_metrics.py --set-key
Uso manuale:   python3 update_metrics.py --force
Con latexmk:   parte da solo (vedi .latexmkrc), al massimo una volta al giorno.

La chiave Elsevier sta in ~/.config/scopus/api_key (o nella variabile
SCOPUS_API_KEY), fuori da questa cartella: cosi' non finisce in uno zip del CV.
Se qualcosa va storto metrics.tex non viene toccato e restano gli ultimi valori.
"""
import argparse
import datetime as dt
import getpass
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AUTHOR_ID = "57843134600"
API_URL = "https://api.elsevier.com/content/search/scopus"
KEY_FILE = Path.home() / ".config" / "scopus" / "api_key"
METRICS = Path(__file__).resolve().parent / "metrics.tex"
PAGE = 25
MONTHS = ("January February March April May June July August September "
          "October November December").split()


def read_key():
    key = os.environ.get("SCOPUS_API_KEY", "").strip()
    if not key and KEY_FILE.exists():
        key = KEY_FILE.read_text(encoding="utf-8").strip()
    return key


def set_key():
    key = getpass.getpass("Chiave API Elsevier (non viene mostrata): ").strip()
    if not key:
        sys.exit("Nessuna chiave inserita.")
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(key)
    os.chmod(KEY_FILE, 0o600)
    print(f"Chiave salvata in {KEY_FILE}")


def fetch_citations(key):
    """Citazioni di ogni documento dell'autore indicizzato da Scopus."""
    counts, total = [], None
    while total is None or len(counts) < total:
        query = urllib.parse.urlencode({
            "query": f"AU-ID({AUTHOR_ID})", "field": "eid,citedby-count",
            "count": PAGE, "start": len(counts)})
        request = urllib.request.Request(
            f"{API_URL}?{query}",
            headers={"X-ELS-APIKey": key, "Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=10) as response:
            results = json.load(response)["search-results"]
        total = int(results["opensearch:totalResults"])
        entries = [e for e in results.get("entry", []) if "error" not in e]
        if not entries:
            break
        counts += [int(e["citedby-count"]) for e in entries]
    if not counts or len(counts) != total:
        raise ValueError(f"risposta incompleta: {len(counts)} documenti su {total}")
    return counts


def h_index(counts):
    return sum(c >= rank for rank, c in enumerate(sorted(counts, reverse=True), 1))


def is_fresh(text, today):
    match = re.search(r"^% fetched: (\d{4}-\d{2}-\d{2})$", text, re.M)
    return bool(match) and match.group(1) == today.isoformat()


def update(text, values):
    for macro, value in values.items():
        text, n = re.subn(rf"(\\newcommand\{{\\{macro}\}})\{{[^}}]*\}}",
                          lambda m: f"{m.group(1)}{{{value}}}", text)
        if n != 1:
            raise ValueError(f"\\{macro} non trovato in {METRICS.name}")
    return text


def main():
    parser = argparse.ArgumentParser(description="Aggiorna gli indicatori Scopus del CV")
    parser.add_argument("--set-key", action="store_true", help="salva la chiave API")
    parser.add_argument("--force", action="store_true", help="aggiorna anche se gia' fatto oggi")
    args = parser.parse_args()
    if args.set_key:
        set_key()
        return 0

    key = read_key()
    if not key:
        print("[scopus] nessuna chiave: uso gli ultimi valori salvati. "
              "Per aggiungerla: python3 update_metrics.py --set-key")
        return 1
    try:
        today = dt.date.today()
        text = METRICS.read_text(encoding="utf-8")
        if is_fresh(text, today) and not args.force:
            return 0
        counts = fetch_citations(key)
        text = update(text, {
            "ScopusCitations": sum(counts), "ScopusH": h_index(counts),
            "ScopusDate": f"{MONTHS[today.month - 1]} {today.year}"})
        text = re.sub(r"^% fetched:.*$", f"% fetched: {today.isoformat()}", text, flags=re.M)
        tmp = METRICS.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, METRICS)
    except urllib.error.HTTPError as err:
        hint = {401: "chiave non valida o non autorizzata", 403: "accesso negato",
                429: "quota esaurita"}.get(err.code, "errore del server")
        print(f"[scopus] HTTP {err.code}, {hint}: valori non aggiornati.")
        return 1
    except (OSError, ValueError, KeyError, TypeError) as err:
        print(f"[scopus] valori non aggiornati: {err}")
        return 1
    print(f"[scopus] {len(counts)} documenti, {sum(counts)} citazioni, h-index {h_index(counts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
