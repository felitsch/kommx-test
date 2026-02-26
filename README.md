# Komm-X API Test

Validierung der Komm-X Public API (Endpoint Region Stuttgart, ID 22921) gegen die offiziellen Ratsinformationssysteme (RIS) der Gemeinden.

## Setup

```bash
pip install requests python-dotenv
cp .env.example .env
# API-Key in .env eintragen
```

## Validierung ausfuehren

```bash
python validate_sessions.py
```

Testet vier Referenz-Sitzungen und vergleicht die API-Ergebnisse mit den RIS:

| Sitzung | RIS | API |
|---------|----:|----:|
| Böblingen, GR 26.11.2025 | 43 Dokumente | 0 |
| Böblingen, GR 05.11.2025 | 38 Dokumente | 0 |
| Leonberg, GR 18.11.2025 | 31 Dokumente | 6 |
| Filderstadt, GR 13.10.2025 | 33 Dokumente | 0 |

## Dateien

- `validate_sessions.py` — Validierungsscript (Hauptscript)
- `kommx_api.py` — API-Client
- `api-documentation.md` — API-Dokumentation
