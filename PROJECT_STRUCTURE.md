# Projekt fájlstruktúra

```
OllamaEmailPOC/
├── data/
│   ├── input/                    # Bemeneti panaszlevelek (.txt, fájlonként egy levél) - csak olvasás
│   └── output/                   # Generált JSON fájlok (levelenként egy, felülírható)
├── schemas/
│   └── complaint_schema.json     # Az iktató rendszer JSON sémája (a kimenet szerkezete)
├── src/
│   └── email_poc/                # A Python csomag
│       ├── __init__.py           # Csomag jelölő, verzió
│       ├── main.py               # Belépési pont: a teljes folyamat vezérlése, CLI kapcsolók
│       ├── config.py             # Beállítások: elérési utak, Ollama host, modellprofilok
│       ├── models.py             # Pydantic modellek a complaint_schema.json alapján
│       ├── schema_check.py       # Indítási ellenőrzés: models.py == complaint_schema.json
│       ├── email_reader.py       # Levelek beolvasása a bemeneti mappából
│       ├── email_processor.py    # LLM feldolgozás (Ollama hívás, prompt, validáció, újrapróbálás)
│       ├── json_writer.py        # A validált adatok mentése JSON fájlba
│       └── logger.py             # Print alapú naplózás időbélyeggel és fázisjelöléssel
├── .gitignore                    # Git által figyelmen kívül hagyott fájlok
├── .python-version               # A projekt Python verziója (uv használja)
├── pyproject.toml                # Projekt metaadatok, függőségek, `email-poc` parancs
├── uv.lock                       # Rögzített függőségverziók (uv)
├── README.md                     # Leírás, telepítés, futtatás
└── PROJECT_STRUCTURE.md          # Ez a fájl
```

## A modulok kapcsolata

```
main.py
 ├── config.py            (beállítások, modellprofil kiválasztása)
 ├── schema_check.py      (models.py ⇄ schemas/complaint_schema.json)
 ├── email_reader.py      → list[EmailMessage]
 ├── email_processor.py   → AutopalyaPotdijPanasz (models.py)
 ├── json_writer.py       → data/output/<név>.json
 └── logger.py            (minden modul ezt használja a naplózáshoz)
```

## Fontosabb elemek

| Fájl | Fő elemek |
|------|-----------|
| `config.py` | `INPUT_DIR`, `OUTPUT_DIR`, `SCHEMA_PATH`, `OLLAMA_HOST`, `MAX_RETRIES`, `ModelProfile`, `MODEL_PROFILES`, `DEFAULT_MODEL`, `get_model_profile()` |
| `models.py` | `AutopalyaPotdijPanasz` (gyökér), `UgyfelAdatok`, `JarmuAdatok`, `PotdijAdatok`, `MatricaAdatok`, `PanaszMetaadatok` |
| `schema_check.py` | `verify_model_matches_schema()`, `find_schema_differences()`, `SchemaMismatchError` |
| `email_reader.py` | `EmailMessage`, `read_emails()` |
| `email_processor.py` | `EmailProcessor` (`check_model()`, `process()`), `SYSTEM_PROMPT`, `EmailProcessingError` |
| `json_writer.py` | `save_json()` |
| `logger.py` | `log(phase, message)` |
