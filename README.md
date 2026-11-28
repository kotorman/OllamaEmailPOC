# OllamaEmailPOC

Proof of concept: autópálya-matrica pótdíj elleni **panaszlevelekből** strukturált,
iktató rendszernek átadható **JSON fájlokat** készít egy lokálisan futó **Ollama** LLM
és **Pydantic** validáció segítségével.

A fájlstruktúra leírása: [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

## Működés

```
data/input/*.txt  ──►  beolvasás  ──►  Ollama LLM (JSON séma kényszerítéssel)
                                              │
data/output/*.json ◄──  mentés  ◄──  Pydantic validáció (hiba esetén 1 újrapróbálás)
```

1. **Indítás**: a program ellenőrzi, hogy a Pydantic modell (`models.py`) egyezik-e a
   `schemas/complaint_schema.json` sémával, valamint hogy elérhető-e az Ollama és a modell.
2. **Beolvasás**: minden `data/input/*.txt` fájl egy levél.
3. **Feldolgozás**: a levél szövege és a JSON séma átkerül az LLM-hez. A választ az LLM
   strukturált kimenetként (`format=<séma>`) adja vissza, amit a Pydantic validál.
4. **Mentés**: levelenként egy JSON a `data/output/` mappába, a bemeneti fájl nevével
   (`complaint_email_1.txt` → `complaint_email_1.json`). A meglévő fájlokat felülírja.

A JSON csak a séma szerinti adatokat tartalmazza. A feldolgozás metaadatai (modell,
időtartam, hibák) a konzolos naplóban jelennek meg.

## Előfeltételek

- Python 3.12+ és [uv](https://docs.astral.sh/uv/)
- Futó [Ollama](https://ollama.com/) (alapértelmezés: `http://localhost:11434`)
- Telepített modell, alapértelmezés szerint `qwen3:14b`:
  ```bash
  ollama pull qwen3:14b
  ```

## Telepítés

```bash
uv sync
```

## Futtatás

```bash
uv run email-poc
```

Alternatíva: `uv run python -m email_poc.main`

Kapcsolók:

| Kapcsoló   | Leírás                    | Alapértelmezés |
|------------|---------------------------|----------------|
| `--model`  | Ollama modell neve        | `OLLAMA_MODEL` env, különben `qwen3:14b` |
| `--input`  | Bemeneti mappa            | `data/input` |
| `--output` | Kimeneti mappa            | `data/output` |

Környezeti változók: `OLLAMA_MODEL`, `OLLAMA_HOST`.

Kilépési kódok: `0` minden levél sikeres, `1` volt hibás levél, `2` indítási hiba
(séma-eltérés, nem elérhető Ollama vagy modell, hiányzó mappa).

### Példa napló

```
[16:07:07] [INDÍTÁS] Pydantic modell ellenőrzése a sémához: complaint_schema.json
[16:07:07] [INDÍTÁS] A Pydantic modell megfelel a JSON sémának
[16:07:09] [INDÍTÁS] Modell elérhető: qwen3:14b (think=False, options={'temperature': 0.0, 'num_ctx': 8192})
[16:07:09] [BEOLVASÁS] 3 fájl található itt: ...\data\input
[16:07:09] [FELDOLGOZÁS] (1/3) complaint_email_1.txt
[16:07:09] [FELDOLGOZÁS]   Ollama hívás (1. próbálkozás)...
[16:13:14] [FELDOLGOZÁS]   Válasz megérkezett (364.7 s, 1181 karakter)
[16:13:14] [VALIDÁCIÓ]   A válasz megfelel a sémának
[16:13:14] [MENTÉS] ...\data\output\complaint_email_1.json
...
[16:20:30] [ÖSSZEGZÉS] 3 sikeres, 0 hibás (összesen 803.0 s)
```

## Modellváltás

```bash
uv run email-poc --model gemma3:12b
# vagy
set OLLAMA_MODEL=gemma4        # Windows cmd
export OLLAMA_MODEL=gemma4     # bash
```

A modellenkénti beállítások a `src/email_poc/config.py` fájl `MODEL_PROFILES`
szótárában vannak (`think`, `temperature`, `num_ctx`). Új modellhez elég egy új sort
felvenni. Listában nem szereplő modellnév is használható, ilyenkor az alapértelmezett
profillal fut. A `think` értéke `None` esetén automatikus: ha a modell támogatja a
„thinking” módot, a program kikapcsolja (gyorsabb), ha nem támogatja, nem küldi el.

## A séma módosítása

A `schemas/complaint_schema.json` és a `src/email_poc/models.py` kézzel van
szinkronban tartva. Ha a séma változik, a Pydantic modellt is frissíteni kell. Az
eltérést (mezőnevek, kötelező mezők, típusok, formátumok, enum értékek) a program
indításkor észleli, kiírja és leáll.

## Ismert korlátok

- CPU-n egy levél feldolgozása több percig tarthat (`qwen3:14b`, kb. 3–6 perc).
- Az LLM kétértelmű helyzetben tévedhet (pl. jármű jellege, panasz oka), ezért a
  kimenetet POC szinten érdemes kézzel ellenőrizni.
- Időzóna-kezelés nincs: a dátum-idő mezők időzóna nélküliek.
