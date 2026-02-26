"""
Validierung: Komm-X API vs. Ratsinformationssysteme
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Testet ob die Komm-X API die Dokumente liefert, die in den offiziellen
Ratsinformationssystemen (RIS) der Gemeinden vorhanden sind.

Referenz-Sitzungen (manuell aus den RIS validiert):
- Böblingen, Gemeinderat 26.11.2025: 43 Dokumente im RIS
- Böblingen, Gemeinderat 05.11.2025: 38 Dokumente im RIS
- Leonberg, Gemeinderat 18.11.2025:  31 Dokumente im RIS
- Filderstadt, Gemeinderat 13.10.2025: 33 Dokumente im RIS

Usage:
    python validate_sessions.py
"""

import json
import sys
from datetime import datetime

from kommx_api import KommXClient


# ── Referenz-Sitzungen ──────────────────────────────────────────────────────
# Manuell validiert aus den offiziellen Ratsinformationssystemen (RIS)

REFERENCE_SESSIONS = [
    {
        "gemeinde": "Böblingen",
        "gremium": "Gemeinderat",
        "date": "26.11.2025",
        "ris_url": "https://boeblingen-sitzungsdienst.komm.one/bi/si0057.asp?__ksinr=1999617",
        "ris_document_count": 43,
        "ris_top_count": 24,
        "plz": "71032",
        "ars": "081150003003",
        "ars_source": "Manuell recherchiert: Statistisches Bundesamt / Gemeindeverzeichnis",
    },
    {
        "gemeinde": "Böblingen",
        "gremium": "Gemeinderat",
        "date": "05.11.2025",
        "ris_url": "https://boeblingen-sitzungsdienst.komm.one/bi/si0057.asp?__ksinr=1999604",
        "ris_document_count": 38,
        "ris_top_count": 18,
        "plz": "71032",
        "ars": "081150003003",
        "ars_source": "Manuell recherchiert: Statistisches Bundesamt / Gemeindeverzeichnis",
    },
    {
        "gemeinde": "Leonberg",
        "gremium": "Gemeinderat",
        "date": "18.11.2025",
        "ris_url": "https://www.leonberg.de/ratsinformationssystem/to010?SILFDNR=2626",
        "ris_document_count": 31,
        "ris_top_count": 26,
        "plz": "71229",
        "ars": "081150028028",
        "ars_source": "Komm-X API-Dokumentation (Beispiel-Response)",
    },
    {
        "gemeinde": "Filderstadt",
        "gremium": "Gemeinderat",
        "date": "13.10.2025",
        "ris_url": "https://filderstadt.gremien.info/meeting/2215",
        "ris_document_count": 33,
        "ris_top_count": 18,
        "plz": "70794",
        "ars": None,  # ARS-Code unbekannt, konnte nicht ermittelt werden
        "ars_source": None,
    },
]


def test_plz_filter(client, session):
    """Test 1: Filterung über Postleitzahl."""
    data = client.search(
        postcodes=[session["plz"]],
        date_from=session["date"],
        date_to=session["date"],
        page_size=100,
        snippets=False,
    )
    total = data["page_info"]["total_count"]
    results = data["results"]

    # Prüfen ob Gemeinde-Dokumente dabei sind (nicht nur Landkreis)
    gemeinde_docs = [
        r for r in results
        if session["gemeinde"].lower() in r["source"]["name"].lower()
        and "Landkreis" not in r["source"]["name"]
    ]
    landkreis_docs = [
        r for r in results
        if "Landkreis" in r["source"]["name"]
    ]

    return {
        "total": total,
        "gemeinde_docs": len(gemeinde_docs),
        "landkreis_docs": len(landkreis_docs),
        "sources": list(set(r["source"]["name"] for r in results)),
    }


def test_ars_filter(client, session):
    """Test 2: Filterung über Amtlichen Regionalschlüssel (ARS)."""
    if not session["ars"]:
        return {"total": 0, "error": "Kein ARS-Code bekannt"}

    data = client.search(
        ars=[session["ars"]],
        date_from=session["date"],
        date_to=session["date"],
        page_size=100,
        snippets=False,
    )
    total = data["page_info"]["total_count"]
    results = data["results"]

    docs = []
    for r in results:
        docs.append({
            "id": r["id"],
            "title": r["title"][:80],
            "initiator": r.get("initiator", ""),
            "type": r.get("type", ""),
        })

    return {
        "total": total,
        "documents": docs,
    }


def test_plz_broad(client, session):
    """Test 3: PLZ-Filter mit breiterem Zeitraum - welche Quellen gibt es?"""
    data = client.search(
        postcodes=[session["plz"]],
        date_from="01.10.2025",
        date_to="30.11.2025",
        page_size=100,
        snippets=False,
    )
    sources = {}
    for r in data["results"]:
        src = r["source"]
        key = src["ars"]
        if key not in sources:
            sources[key] = {
                "name": src["name"],
                "fullname": src["fullname"],
                "ars": src["ars"],
                "count_in_sample": 0,
            }
        sources[key]["count_in_sample"] += 1

    return {
        "total": data["page_info"]["total_count"],
        "sources": list(sources.values()),
    }


def run_validation():
    """Alle Tests ausfuehren und Ergebnisse ausgeben."""
    print("=" * 70)
    print("KOMM-X API VALIDIERUNG")
    print(f"Datum: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    print("=" * 70)

    client = KommXClient()

    results = []

    for session in REFERENCE_SESSIONS:
        print(f"\n{'─' * 70}")
        print(f"  {session['gemeinde']} — {session['gremium']} — {session['date']}")
        print(f"  RIS: {session['ris_url']}")
        if session["ris_document_count"]:
            print(f"  Erwartete Dokumente (RIS): {session['ris_document_count']}")
        print(f"{'─' * 70}")

        # Test 1: PLZ-Filter
        print(f"\n  [Test 1] PLZ-Filter: postcode[]={session['plz']}")
        plz_result = test_plz_filter(client, session)
        print(f"    Treffer gesamt:     {plz_result['total']}")
        print(f"    Gemeinde-Dokumente: {plz_result['gemeinde_docs']}")
        print(f"    Landkreis-Dokumente:{plz_result['landkreis_docs']}")
        print(f"    Quellen:            {plz_result['sources']}")
        if plz_result["gemeinde_docs"] == 0 and plz_result["total"] > 0:
            print(f"    ⚠ PLZ liefert nur Landkreis-Dokumente, keine Gemeinde-Dokumente")
        elif plz_result["total"] == 0:
            print(f"    ⚠ PLZ liefert gar keine Treffer fuer dieses Datum")

        # Test 2: ARS-Filter
        print(f"\n  [Test 2] ARS-Filter: ars[]={session.get('ars', '???')}")
        if session["ars"]:
            print(f"    ARS-Quelle: {session['ars_source']}")
        ars_result = test_ars_filter(client, session)
        if "error" in ars_result:
            print(f"    ⚠ {ars_result['error']}")
            print(f"    → Fuer Filderstadt konnte kein ARS-Code ermittelt werden.")
            print(f"      Getestete Codes (alle lieferten Wildcard-Ergebnisse):")
            print(f"      081160020020, 081160020000, 081165003020")
        else:
            print(f"    Treffer: {ars_result['total']}")
            for doc in ars_result["documents"]:
                print(f"      [{doc['id']}] {doc['initiator']}: {doc['title']}")

        # Vergleich
        expected = session["ris_document_count"]
        api_count = ars_result["total"] if "error" not in ars_result else 0
        print(f"\n  [Vergleich]")
        if expected:
            print(f"    RIS:      {expected} Dokumente")
        else:
            print(f"    RIS:      ? (nicht validiert)")
        print(f"    API/PLZ:  {plz_result['gemeinde_docs']} Gemeinde-Dokumente")
        print(f"    API/ARS:  {api_count} Dokumente")
        if expected and api_count > 0:
            pct = (api_count / expected) * 100
            print(f"    Abdeckung: {pct:.0f}% ({api_count}/{expected})")
        elif expected:
            print(f"    Abdeckung: 0% (0/{expected})")

        # Test 3: Quellen-Übersicht
        print(f"\n  [Test 3] Verfuegbare Quellen fuer PLZ {session['plz']} (Okt-Nov 2025):")
        broad_result = test_plz_broad(client, session)
        for src in broad_result["sources"]:
            print(f"    ARS {src['ars']}: {src['name']} ({src['count_in_sample']} Dokumente in Stichprobe)")
            print(f"      {src['fullname']}")

        results.append({
            "session": session,
            "plz_result": plz_result,
            "ars_result": ars_result,
            "broad_result": broad_result,
        })

    # ── Zusammenfassung ─────────────────────────────────────────────────────
    print(f"\n{'=' * 70}")
    print("ZUSAMMENFASSUNG")
    print(f"{'=' * 70}")
    print()
    print(f"{'Sitzung':<35} {'RIS':>5} {'API/PLZ':>8} {'API/ARS':>8} {'Abdeckung':>10}")
    print(f"{'─' * 35} {'─' * 5} {'─' * 8} {'─' * 8} {'─' * 10}")
    for r in results:
        s = r["session"]
        label = f"{s['gemeinde']} {s['date']}"
        ris = str(s["ris_document_count"] or "?")
        plz = str(r["plz_result"]["gemeinde_docs"])
        ars = str(r["ars_result"]["total"]) if "error" not in r["ars_result"] else "—"
        if s["ris_document_count"] and "error" not in r["ars_result"] and r["ars_result"]["total"] > 0:
            pct = f"{(r['ars_result']['total'] / s['ris_document_count']) * 100:.0f}%"
        elif s["ris_document_count"]:
            pct = "0%"
        else:
            pct = "—"
        print(f"{label:<35} {ris:>5} {plz:>8} {ars:>8} {pct:>10}")

    print()
    print("ERKENNTNISSE:")
    print()
    print("1. PLZ-FILTER: Liefert ausschliesslich Landkreis-Dokumente,")
    print("   keine Gemeinde-Dokumente. Nicht nutzbar fuer unseren Anwendungsfall.")
    print()
    print("2. ARS-FILTER: Funktioniert grundsaetzlich fuer Leonberg und Boeblingen,")
    print("   aber die Daten sind unvollstaendig.")
    print()
    print("3. ARS-CODES: Muessen manuell ueber externe Quellen (Stat. Bundesamt)")
    print("   recherchiert werden. Die API bietet keine Moeglichkeit, verfuegbare")
    print("   Gemeinden und deren ARS-Codes abzufragen. Nicht skalierbar.")
    print()
    print("4. FILDERSTADT: Kein gueltiger ARS-Code ermittelbar. Alle getesteten")
    print("   Codes liefern Wildcard-Ergebnisse (gesamter Datenbestand).")
    print("   Gemeinde scheint im Endpoint nicht enthalten zu sein.")

    # JSON-Export
    export = {
        "validation_date": datetime.now().isoformat(timespec="seconds"),
        "endpoint_id": "22921",
        "results": [],
    }
    for r in results:
        s = r["session"]
        export["results"].append({
            "gemeinde": s["gemeinde"],
            "gremium": s["gremium"],
            "date": s["date"],
            "plz": s["plz"],
            "ars": s["ars"],
            "ris_url": s["ris_url"],
            "ris_document_count": s["ris_document_count"],
            "api_plz_total": r["plz_result"]["total"],
            "api_plz_gemeinde_docs": r["plz_result"]["gemeinde_docs"],
            "api_ars_total": r["ars_result"]["total"] if "error" not in r["ars_result"] else None,
            "api_ars_documents": r["ars_result"].get("documents", []),
        })

    json_path = "validation_results.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(export, f, indent=2, ensure_ascii=False)
    print(f"\nErgebnisse exportiert: {json_path}")


if __name__ == "__main__":
    try:
        run_validation()
    except KeyboardInterrupt:
        print("\nAbgebrochen.")
        sys.exit(130)
    except Exception as e:
        print(f"Fehler: {e}", file=sys.stderr)
        sys.exit(1)
