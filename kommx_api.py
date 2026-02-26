"""
Komm-X Public API Client
~~~~~~~~~~~~~~~~~~~~~~~~~

Universeller Client fuer die Komm-X Public API (kommunale Dokumente).
Endpoint: Region Stuttgart (ID 22921, ~13.7 Mio. Dokumente).

Usage als Library:
    from kommx_api import KommXClient
    client = KommXClient()
    results = client.search(postcodes=["71229"], date_from="01.01.2026")

Usage als CLI:
    python kommx_api.py search --postcodes 71229 --date-from 01.01.2026
    python kommx_api.py count
    python kommx_api.py download <doc-url> --format pdf
"""

import argparse
import json
import os
import sys
import time

import requests
from dotenv import load_dotenv


class KommXAPIError(Exception):
    """Fehler bei der Komm-X API Kommunikation."""

    def __init__(self, status_code, message):
        self.status_code = status_code
        self.message = message
        super().__init__(f"HTTP {status_code}: {message}")


class KommXClient:
    """Client fuer die Komm-X Public API."""

    BASE_URL = "https://komm-x.de"
    RATE_LIMIT = 60  # requests per minute

    STATUS_MESSAGES = {
        400: "Ungueltiger Parameter",
        403: "Ungueltiger API-Key",
        404: "Unbekannter Endpoint",
        429: "Rate-Limit ueberschritten (max 60/min)",
        500: "Interner Server-Fehler (Solr)",
    }

    def __init__(self, api_key=None, endpoint_id="22921", base_url=None):
        if api_key is None:
            load_dotenv()
            api_key = os.getenv("KOMMX_API_KEY")
        if not api_key:
            raise ValueError("KOMMX_API_KEY nicht gefunden. Setze ihn in .env oder uebergib ihn direkt.")
        self.api_key = api_key
        self.endpoint_id = endpoint_id
        self.base_url = base_url or self.BASE_URL

    @property
    def search_url(self):
        return f"{self.base_url}/de/public-api/api/{self.endpoint_id}/search"

    def _build_form_data(self, page=1, page_size=10, snippets=True,
                         postcodes=None, ars=None, date_from=None, date_to=None):
        data = {
            "api_key": self.api_key,
            "page": page,
            "page_size": page_size,
            "snippets": "true" if snippets else "false",
        }
        if date_from:
            data["date_from"] = date_from
        if date_to:
            data["date_to"] = date_to
        # Arrays werden als postcode[]=X&postcode[]=Y gesendet
        form_pairs = list(data.items())
        for pc in (postcodes or []):
            form_pairs.append(("postcode[]", pc))
        for a in (ars or []):
            form_pairs.append(("ars[]", a))
        return form_pairs

    def _request(self, **kwargs):
        form_data = self._build_form_data(**kwargs)
        resp = requests.post(self.search_url, data=form_data, timeout=30)
        if resp.status_code != 200:
            msg = self.STATUS_MESSAGES.get(resp.status_code, resp.text[:200])
            raise KommXAPIError(resp.status_code, msg)
        return resp.json()

    def search(self, page=1, page_size=10, snippets=True,
               postcodes=None, ars=None, date_from=None, date_to=None):
        """Einzelne Seite abrufen. Gibt das vollstaendige API-Response-Dict zurueck."""
        return self._request(
            page=page, page_size=page_size, snippets=snippets,
            postcodes=postcodes, ars=ars, date_from=date_from, date_to=date_to,
        )

    def search_all(self, page_size=100, snippets=True,
                   postcodes=None, ars=None, date_from=None, date_to=None,
                   delay=1.1):
        """Generator der alle Seiten durchiteriert. Yielded einzelne Result-Dicts."""
        page = 1
        while True:
            data = self.search(
                page=page, page_size=page_size, snippets=snippets,
                postcodes=postcodes, ars=ars, date_from=date_from, date_to=date_to,
            )
            for result in data["results"]:
                yield result
            page_info = data["page_info"]
            if page >= page_info["num_pages"]:
                break
            page += 1
            time.sleep(delay)

    def get_total_count(self, postcodes=None, ars=None, date_from=None, date_to=None):
        """Nur die Gesamtzahl der Treffer abfragen (page_size=1 fuer minimalen Traffic)."""
        data = self.search(
            page=1, page_size=1, snippets=False,
            postcodes=postcodes, ars=ars, date_from=date_from, date_to=date_to,
        )
        return data["page_info"]["total_count"]

    def download_document(self, doc_url, fmt="pdf"):
        """PDF oder Markdown eines Dokuments herunterladen. Gibt bytes zurueck."""
        if fmt == "md":
            doc_url = doc_url.replace("/pdf/", "/markdown/").replace(".pdf", ".md")
        elif fmt == "pdf" and "/markdown/" in doc_url:
            doc_url = doc_url.replace("/markdown/", "/pdf/").replace(".md", ".pdf")
        resp = requests.get(doc_url, timeout=30)
        if resp.status_code != 200:
            raise KommXAPIError(resp.status_code, f"Download fehlgeschlagen: {doc_url}")
        return resp.content


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_results(data, short=False):
    """Ergebnisse formatiert ausgeben."""
    page_info = data["page_info"]
    print(f"\n--- Seite {page_info['page_index']} / {page_info['num_pages']} "
          f"({page_info['total_count']} Treffer gesamt) ---\n")
    for doc in data["results"]:
        if short:
            print(f"  [{doc['id']}] {doc['date']}  {doc['source']['name']}")
            print(f"    {doc['title'][:100]}")
            print()
        else:
            print(json.dumps(doc, indent=2, ensure_ascii=False))
            print()


def main():
    parser = argparse.ArgumentParser(
        description="Komm-X Public API Client",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Beispiele:
  python kommx_api.py search
  python kommx_api.py search --postcodes 71229 76530 --date-from 01.01.2026 --page-size 5
  python kommx_api.py search --ars 082110000000
  python kommx_api.py count --date-from 01.01.2026
  python kommx_api.py search --page-size 50 --output results.json
  python kommx_api.py download https://static.komm-x.de/doc/abc123 --format pdf
""",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # -- search --
    sp_search = sub.add_parser("search", help="Dokumente suchen")
    sp_search.add_argument("--page", type=int, default=1)
    sp_search.add_argument("--page-size", type=int, default=10)
    sp_search.add_argument("--no-snippets", action="store_true")
    sp_search.add_argument("--postcodes", nargs="+", default=None)
    sp_search.add_argument("--ars", nargs="+", default=None)
    sp_search.add_argument("--date-from", default=None)
    sp_search.add_argument("--date-to", default=None)
    sp_search.add_argument("--output", "-o", default=None, help="Ergebnisse als JSON speichern")
    sp_search.add_argument("--json", action="store_true", help="JSON statt Kurzuebersicht ausgeben")
    sp_search.add_argument("--endpoint", default="22921", help="Endpoint-ID (default: 22921)")

    # -- count --
    sp_count = sub.add_parser("count", help="Nur Trefferzahl anzeigen")
    sp_count.add_argument("--postcodes", nargs="+", default=None)
    sp_count.add_argument("--ars", nargs="+", default=None)
    sp_count.add_argument("--date-from", default=None)
    sp_count.add_argument("--date-to", default=None)
    sp_count.add_argument("--endpoint", default="22921")

    # -- download --
    sp_dl = sub.add_parser("download", help="Dokument herunterladen (PDF/Markdown)")
    sp_dl.add_argument("url", help="Dokument-URL (z.B. https://static.komm-x.de/doc/...)")
    sp_dl.add_argument("--format", choices=["pdf", "md"], default="pdf")
    sp_dl.add_argument("--output", "-o", default=None, help="Zieldatei (default: stdout/auto)")
    sp_dl.add_argument("--endpoint", default="22921")

    args = parser.parse_args()

    try:
        client = KommXClient(endpoint_id=getattr(args, "endpoint", "22921"))

        if args.command == "search":
            data = client.search(
                page=args.page,
                page_size=args.page_size,
                snippets=not args.no_snippets,
                postcodes=args.postcodes,
                ars=args.ars,
                date_from=args.date_from,
                date_to=args.date_to,
            )
            if args.output:
                with open(args.output, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                print(f"Gespeichert: {args.output} ({data['page_info']['total_count']} Treffer)")
            else:
                _print_results(data, short=not args.json)

        elif args.command == "count":
            total = client.get_total_count(
                postcodes=args.postcodes,
                ars=args.ars,
                date_from=args.date_from,
                date_to=args.date_to,
            )
            print(f"Treffer: {total:,}")

        elif args.command == "download":
            content = client.download_document(args.url, fmt=args.format)
            if args.output:
                with open(args.output, "wb") as f:
                    f.write(content)
                print(f"Gespeichert: {args.output} ({len(content):,} bytes)")
            else:
                if args.format == "md":
                    sys.stdout.write(content.decode("utf-8", errors="replace"))
                else:
                    sys.stdout.buffer.write(content)

    except KommXAPIError as e:
        print(f"API-Fehler: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nAbgebrochen.")
        sys.exit(130)


if __name__ == "__main__":
    main()
