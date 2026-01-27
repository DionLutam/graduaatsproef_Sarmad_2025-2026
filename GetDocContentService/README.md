# GetDocContentService

Een robuuste Python worker service voor het ophalen en verwerken van KMEHR-documenten via Mirth Connect integratie.

## Overzicht

Deze service is ontwikkeld als onderdeel van de fusie tussen AZ Sint-Lucas en AZ Jan Palfijn binnen het ETL-proces voor documentmigratie. De worker verwerkt taken uit een SQL Server queue, haalt medische documenten op via Mirth Connect (KMEHR-standaard), en slaat de geëxtraheerde content op in de database.

### Belangrijkste functionaliteiten

- **Queue-based verwerking**: Atomische task claiming met `ROWLOCK, READPAST, UPDLOCK` voor concurrency
- **KMEHR-integratie**: XML request/response verwerking volgens Belgische eHealth standaard
- **Automatische retry**: Exponential backoff bij database/Mirth connectieproblemen
- **Graceful shutdown**: Ondersteunt `SIGINT`/`SIGTERM` voor nette afsluiting
- **Text extractie**: Automatische tekstextractie uit PDF/RTF documenten voor NLP

## Projectstructuur

```
GetDocContentService/
├── app/
│   ├── config.py          # Pydantic settings (env variabelen)
│   ├── db.py              # Database connectie en queries
│   ├── exceptions.py      # Custom exception hiërarchie
│   ├── kmehr_builder.py   # KMEHR XML request generatie
│   ├── kmehr_parser.py    # KMEHR response parsing
│   ├── logging_config.py  # Loguru configuratie
│   ├── mirth_client.py    # HTTP client voor Mirth Connect
│   ├── models.py          # Pydantic datamodellen
│   ├── template_loader.py # Template loading uit database
│   ├── text_extract.py    # PDF/RTF text extractie
│   └── worker.py          # Hoofdlogica worker loop
├── requirements.txt
└── README.md
```

## Vereisten

- Python 3.11+
- SQL Server met ODBC Driver 17
- Toegang tot Mirth Connect endpoint
- `.env` bestand met configuratie

## Installatie

### 1. Clone repository

```bash
git clone <repository-url>
cd GetDocContentService
```

### 2. Virtual environment aanmaken

```bash
python -m venv venv
venv\Scripts\activate  # Windows
# of
source venv/bin/activate  # Linux/Mac
```

### 3. Dependencies installeren

```bash
pip install -r requirements.txt
```

### 4. Environment configuratie

Maak een `.env` bestand aan in de root directory:

```env
# Database
DB_SERVER=your-server-name
DB_NAME=EtlDB
DB_USER=your-username
DB_PASSWORD=your-password
DB_DRIVER=ODBC Driver 17 for SQL Server

# Worker
WORKER_NAME=worker1
WORKER_POLL_INTERVAL=2

# Mirth
MIRTH_URLS={"primuz.transactiondetail": "http://mirth-server:7040/services/WSUZBrusselCoZoEHR"}
MIRTH_TIMEOUT_CONNECT=5
MIRTH_TIMEOUT_READ=30

# Logging
LOG_LEVEL=INFO
LOG_FILE_PATH=logs/worker.log
LOG_ROTATION=1 day
LOG_RETENTION=7 days
```

## Gebruik

### Worker starten

```bash
python -m app.worker
```

De worker draait continu en:

1. Pollt de `primuz.document_tasks_queue` tabel voor nieuwe taken
2. Claimt een taak atomisch (status → `INPROGRESS`)
3. Bouwt KMEHR request op basis van payload en template
4. Stuurt request naar Mirth Connect
5. Parset KMEHR response en extraheert document content
6. Slaat content op in `primuz.document_content`
7. Markeert taak als `COMPLETED` of `FAILED`

### Stoppen

Gebruik `Ctrl+C` of stuur `SIGTERM` voor graceful shutdown.

## Database Schema

### Queue tabel (`primuz.document_tasks_queue`)

| Kolom       | Type     | Beschrijving                               |
| ----------- | -------- | ------------------------------------------ |
| task_id     | INT      | Primary key                                |
| task_type   | VARCHAR  | Type taak (bepaalt template)               |
| payload     | NVARCHAR | JSON met pat_id en doc_id                  |
| status      | INT      | 1=Pending, 2=InProgress, 3=Done, 92=Failed |
| priority    | INT      | Lagere waarde = hogere prioriteit          |
| status_info | NVARCHAR | Foutmelding bij failure                    |

### Content tabel (`primuz.document_content`)

| Kolom            | Type     | Beschrijving                     |
| ---------------- | -------- | -------------------------------- |
| document_meta_id | INT      | FK naar task_id                  |
| raw_content      | NVARCHAR | Base64-encoded document          |
| mime_type        | VARCHAR  | MIME type (application/pdf, etc) |
| kmehr_xml        | NVARCHAR | Originele KMEHR response         |
| text_plain       | NVARCHAR | Geëxtraheerde tekst              |

## Error Handling

De service gebruikt een hiërarchische exception structuur:

```
WorkerError
├── DatabaseError
│   ├── JobNotFoundError
│   └── JobAlreadyProcessingError
├── TemplateError
│   ├── TemplateNotFoundError
│   └── TemplateInvalidError
├── PayloadError
│   ├── PayloadInvalidError
│   └── PayloadValidationError
├── MirthError
│   ├── MirthConnectionError
│   ├── MirthTimeoutError
│   └── MirthHTTPError
└── KmehrError
    ├── KmehrParserError
    └── KmehrContentNotFoundError
```

Elke exception categorie heeft specifieke error handling in de worker loop.

## Logging

Logging wordt verzorgd door [Loguru](https://github.com/Delgan/loguru):

- **Console**: Gekleurde output voor development
- **File**: Roterende logbestanden (`logs/worker.log`)
- **Configureerbaar**: Via `LOG_LEVEL`, `LOG_ROTATION`, `LOG_RETENTION`

Voorbeeld output:

```
2025-01-27 10:30:15.123 | INFO     | Worker starting
2025-01-27 10:30:15.456 | INFO     | DB connected in 0.234s
2025-01-27 10:30:15.789 | INFO     | Templates loaded: 3
2025-01-27 10:30:16.012 | INFO     | Claimed task_id=42 task_type=primuz.transactiondetail
2025-01-27 10:30:17.345 | INFO     | Task 42: completed (mime=application/pdf)
```

## Dependencies

Belangrijkste libraries:

| Package        | Versie | Doel                                  |
| -------------- | ------ | ------------------------------------- |
| pydantic       | 2.x    | Data validatie en settings management |
| pyodbc         | 5.x    | SQL Server database connectie         |
| requests/httpx | -      | HTTP client voor Mirth Connect        |
| loguru         | 0.7+   | Logging                               |
| tenacity       | 8.x    | Retry mechanisme                      |

Zie `requirements.txt` voor volledige lijst.

## Ontwikkeld voor

Dit project is ontwikkeld als graduaatsproef voor HOGENT (Graduaat Programmeren) in samenwerking met het UZ Brussel, ter ondersteuning van de fusie AZ Sint-Lucas / AZ Jan Palfijn documentmigratie.

## Auteur

**Jan Sarmad**  
Promotor: Wim Devlaux  
Co-promotor: Mario Crevits
