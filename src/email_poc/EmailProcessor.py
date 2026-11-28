import json
from typing import Literal
from ollama import chat
from pydantic import BaseModel, Field


# 1. Definiáljuk a várt JSON struktúrát
class EmailAdatok(BaseModel):
  felado_nev: str = Field(
      description="A feladó teljes neve, ha szerepel a levélben"
  )
  kategoria: Literal["szamla", "reklamacio", "ajanlatkeres", "egyeb"]
  surgos: bool = Field(description="Igaz, ha a levél sürgősségre utal")
  hatarido: str | None = Field(
      description="Említett határidő ÉÉÉÉ-HH-NN formátumban, vagy null"
  )
  osszefoglalo: str = Field(
      description="Rövid, 1 mondatos magyar összefoglaló a kérésről"
  )


# 2. A feldolgozandó e-mail szövege
email_szoveg = """
Tisztelt Ügyfélszolgálat!
Kovács János vagyok a Példa Kft.-től. A tegnap kiállított számlán hibás az adószámunk, 
kérem sürgősen javítsák ki legkésőbb 2026. december 2-ig!
Üdvözlettel, János
"""

# 3. Hívás a lokális Ollama felé (alapértelmezetten a localhost:11434 porton éri el)
response = chat(
    model="gemma4-email",
    messages=[
        {
            "role": "user",
            "content": (
                f"Elemezd az alábbi e-mailt és nyerd ki az adatokat:\n\n{email_szoveg}"
            ),
        }
    ],
    format=EmailAdatok.model_json_schema(),  # Szigorú JSON séma kényszerítés
    think=False,  # Kikapcsolja a belső gondolkodást -> sokkal gyorsabb CPU-n
    options={
        "temperature": 0.0,
        "num_ctx": 4096,
    },
)

# 4. Eredmény feldolgozása és validálása Python objektummá
eredmeny = EmailAdatok.model_validate_json(response.message.content)

# Kiírás formázott JSON-ként
print(eredmeny.model_dump_json(indent=2))
