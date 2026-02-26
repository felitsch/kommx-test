# Komm-X Public API Documentation

**API Version:** 1.0.0
**Base URL:** `https://komm-x.de`
**Source:** https://komm-x.de/de/public-api/documentation

## Overview

Search endpoint for retrieving documents with filtering, pagination, and optional text snippets. The search term is fixed; contact the Komm-X team if you require a different search term.

Visit your [Profile Settings](https://komm-x.de/de/profile/data) to view available endpoints.

---

## Authentication

**Type:** API Key (`ApiKeyAuth`) — passed as `api_key` parameter in the **request body** (form-encoded).

A valid API key is required for all requests.

---

## Account Details

| Field          | Value                                              |
|---------------|----------------------------------------------------|
| Username       | `RatsRadar_API`                                    |
| Endpoint Name  | API Region Stuttgart                               |
| Endpoint ID    | `22921`                                            |
| Endpoint URL   | `https://komm-x.de/de/public-api/api/22921/search` |
| Query          | `*` (all documents)                                |

---

## POST `/de/public-api/api/{endpointId}/search`

Executes a search with given filters and parameters to the given `endpointId`. Requires a valid API key for access.

### Path Parameters

| Parameter    | Type   | Required | Description                          |
|-------------|--------|----------|--------------------------------------|
| `endpointId` | string | **yes**  | Identifier of the search endpoint.   |

### Request Body

**Content-Type:** `application/x-www-form-urlencoded`

Fields to control the search. All filter fields (`postcode[]`, `ars[]`, `date_from`, `date_to`) are combined using **OR logic**.

| Parameter     | Type              | Default | Constraints   | Description                                                              |
|--------------|-------------------|---------|---------------|--------------------------------------------------------------------------|
| `api_key`     | string            |         | **required**  | API key for authentication.                                               |
| `page`        | integer           | `1`     | >= 1          | Index of the result page (1-based).                                       |
| `page_size`   | integer           | `10`    | 1 .. 100      | Number of documents per page.                                             |
| `snippets`    | boolean           | `true`  |               | Whether to include highlighted text snippets and hits for search match.    |
| `postcode[]`  | Array of strings  | `[]`    |               | Optional list of 5-digit postcodes to filter search.                      |
| `ars[]`       | Array of strings  |         |               | Optional list of numeric ARS ("Amtliche Regionalschluessel") keys to filter search. |
| `date_from`   | string (date)     |         |               | Start date for filtering results in format `DD.MM.YYYY`.                  |
| `date_to`     | string (date)     |         |               | End date for filtering results in format `DD.MM.YYYY`.                    |

### Request Example

```
POST /de/public-api/api/{endpointId}/search
Content-Type: application/x-www-form-urlencoded

page=3&page_size=20&snippet=true&date_from=01.01.2025&date_to=30.06.2025&postcode[]=24321&postcode[]=23746&ars[]=1168124437&ars[]=1173859864
```

### Responses

| Status | Description                                                        |
|--------|--------------------------------------------------------------------|
| `200`  | Successful.                                                        |
| `400`  | Invalid parameter (more details in response text).                 |
| `403`  | Invalid API key.                                                   |
| `404`  | Unknown or invalid endpoint.                                       |
| `429`  | Rate limit exceeded (60 requests per minute).                      |
| `500`  | Search failed due to internal error (e.g., search engine (Solr) error). |

### Response Example (200)

```json
{
  "results": [
    {
      "id": 17101907,
      "source": {
        "name": "Leonberg",
        "fullname": "Deutschland - Baden-Württemberg - Landkreise - Landkreis Böblingen - Gemeinden - Leonberg",
        "ars": "081150028028",
        "postcodes": ["71229"]
      },
      "date": "30.09.2025",
      "import_timestamp": "2023-05-30T08:40:06.883945",
      "title": "Sitzung des Gemeinderates am Di., 30.09.2025",
      "initiator": "Gemeinderat",
      "type": "Bekanntmachung",
      "fulltext": "Sitzung des Gemeinderates ... (gekürzt)",
      "url": "https://static.komm-x.de/doc/64c897b2e3279c2118c3687bb1b7346c",
      "snippets": "\nSitzung des Gemeinderates\nSitzungstermin:\nDienstag, 30.09.2025, 19:00 Uhr\nOrt, Raum:\nRathaus Sitzungssaal groß RL023, Belforter Platz 1, 71229 Leonberg\n..."
    },
    {
      "id": 17106482,
      "source": {
        "name": "Jettingen",
        "fullname": "Deutschland - Baden-Württemberg - Landkreise - Landkreis Böblingen - Verbandsgemeinden - GVV Oberes Gäu - Jettingen",
        "ars": "081155005053",
        "postcodes": ["71131"]
      },
      "date": "30.09.2025",
      "import_timestamp": "2023-05-30T09:10:08.547097",
      "title": "Sitzung Gemeinderat am 16.09.2025: Beschluss",
      "initiator": "Gemeinderat",
      "type": "Beschluss",
      "fulltext": "Beschlussauszug ... (gekürzt)",
      "url": "https://static.komm-x.de/doc/89764a1fb0c098d88a249cdc32b86419",
      "council_session_url": "https://www.leonberg.de/ratsinformationssystem/to010?SILFDNR=2623&refresh=false",
      "snippets": "Beschlussauszug\nder öffentlichen Sitzung des Gemeinderates\nam 16.09.2025\n..."
    }
  ],
  "page_info": {
    "total_count": 33584,
    "page_index": 1,
    "num_pages": 16792
  },
  "errors": []
}
```

### Response Schema

#### Root Object

| Field       | Type            | Description                          |
|------------|-----------------|--------------------------------------|
| `results`   | Array of Object | List of matching documents.          |
| `page_info` | Object          | Pagination metadata.                 |
| `errors`    | Array           | List of errors (empty on success).   |

#### Result Object

| Field                 | Type    | Description                                                                 |
|----------------------|---------|-----------------------------------------------------------------------------|
| `id`                  | integer | Unique document ID.                                                         |
| `source`              | Object  | Information about the municipality/source.                                   |
| `source.name`         | string  | Name of the municipality.                                                    |
| `source.fullname`     | string  | Full hierarchical name (Country - State - District - Municipality).          |
| `source.ars`          | string  | Amtlicher Regionalschluessel (official regional key).                        |
| `source.postcodes`    | Array of strings | List of postcodes for this municipality.                            |
| `date`                | string  | Document date in format `DD.MM.YYYY`.                                        |
| `import_timestamp`    | string  | Timestamp when the document was imported (ISO 8601).                         |
| `title`               | string  | Document title.                                                              |
| `initiator`           | string  | Initiator of the document (e.g., "Gemeinderat").                             |
| `type`                | string  | Document type (e.g., "Bekanntmachung", "Beschluss").                         |
| `fulltext`            | string  | Full text of the document (plain text).                                      |
| `fulltext_md`         | string  | Full text as Markdown (with formatting preserved).                           |
| `url`                 | string  | URL to the PDF document on Komm-X storage.                                   |
| `url_md`              | string  | URL to the Markdown version of the document.                                 |
| `council_session_url` | string  | (optional) URL to the original council session/meeting page.                 |
| `snippets`            | string  | (when `snippets=true`) Highlighted text snippets matching the search term (HTML `<em>` tags). |

#### Page Info Object

| Field         | Type    | Description                              |
|--------------|---------|------------------------------------------|
| `total_count` | integer | Total number of matching documents.       |
| `page_index`  | integer | Current page index (1-based).             |
| `num_pages`   | integer | Total number of pages.                    |

---

## Rate Limits

- **60 requests per minute** per API key.

## Notes

- Filter fields (`postcode[]`, `ars[]`, `date_from`, `date_to`) are combined using **OR logic**.
- The search term is fixed per endpoint; contact Komm-X to change it.
- Snippets contain HTML `<em>` tags to highlight matching text.
- Document PDFs: `https://storage.komm-x.de/media/{ars_prefix}/pdf/{year-month}/{hash}.pdf`
- Document Markdown: `https://storage.komm-x.de/media/{ars_prefix}/markdown/{year-month}/{hash}.md`
- Total documents in "Region Stuttgart" endpoint: ~13.7 million (as of 2026-02-25).
