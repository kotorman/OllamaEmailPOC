"""Levelek feldolgozása a lokális Ollama LLM-mel, Pydantic validációval."""

import json
import time

from ollama import Client, ResponseError
from pydantic import BaseModel, ValidationError

from email_poc.config import ModelProfile
from email_poc.email_reader import EmailMessage
from email_poc.logger import log

SYSTEM_PROMPT = """Te egy adatkinyerő asszisztens vagy, amely autópálya-matrica pótdíj \
elleni magyar nyelvű panaszlevelekből strukturált adatot készít egy iktató rendszer számára.

Szabályok:
- Kizárólag a levélben ténylegesen szereplő információt használd, semmit ne találj ki.
- Ha egy adat nem szerepel a levélben, az értéke legyen null (tömb esetén üres lista).
- A séma leírásaiban szereplő példák ("Pl. ...") csak a formátumot mutatják; \
soha ne írd be őket értékként, ha a levélben nem szerepelnek.
- Dátum formátuma: ÉÉÉÉ-HH-NN (pl. 2026-10-03).
- Dátum és idő formátuma: ÉÉÉÉ-HH-NNTÓÓ:PP:MM, időzóna nélkül (pl. 2026-10-03T14:22:00).
- Egy dátum mezőt csak akkor tölts ki, ha a levél kifejezetten az adott eseményhez ad meg dátumot. Más esemény dátumát (pl. az úthasználat napját) soha ne használd helyette; ilyenkor az érték null. A level_kelte csak akkor legyen kitöltve, ha a levél dátummal van keltezve.
- Ha csak dátum ismert egy dátum-idő mezőhöz, az idő legyen 00:00:00.
- Összegeket számként add meg, szóközök és pénznem nélkül (pl. 26640).
- A rendszámokat a levélben szereplő formában add meg.
- Ha nincs ügyiratszám, de van hivatkozási szám, azt használd ügyiratszámként.
- Az ugyfel_kerese mező rövid, magyar nyelvű összefoglaló legyen.
- A választ kizárólag a megadott JSON séma szerint add meg.

A JSON séma:
{schema}
"""


class EmailProcessingError(Exception):
    """A levél feldolgozása nem sikerült (Ollama hiba vagy nem valid válasz)."""


class EmailProcessor:
    """Egy levél szövegéből a megadott Pydantic modell szerinti adatot nyer ki."""

    def __init__(
        self,
        profile: ModelProfile,
        output_model: type[BaseModel],
        host: str,
        max_retries: int = 1,
    ) -> None:
        self.profile = profile
        self.output_model = output_model
        self.max_retries = max_retries
        self.client = Client(host=host)
        self.json_schema = output_model.model_json_schema()
        self.system_prompt = SYSTEM_PROMPT.format(
            schema=json.dumps(self.json_schema, ensure_ascii=False, indent=2)
        )
        self.think: bool | None = profile.think

    def check_model(self) -> None:
        """Ellenőrzi, hogy elérhető-e az Ollama és telepítve van-e a modell.

        Ha a profilban a think nincs megadva, a modell képességei alapján dönt.
        """
        try:
            installed = [m.model for m in self.client.list().models]
        except Exception as exc:  # kapcsolódási hiba (pl. nem fut az Ollama)
            raise EmailProcessingError(f"Az Ollama nem érhető el: {exc}") from exc

        if self.profile.name not in installed:
            raise EmailProcessingError(
                f"A '{self.profile.name}' modell nincs telepítve. "
                f"Elérhető modellek: {', '.join(installed) or '-'}. "
                f"Telepítés: ollama pull {self.profile.name}"
            )

        if self.think is None:
            capabilities = self.client.show(self.profile.name).capabilities or []
            # Thinking-képes modellnél kikapcsoljuk (gyorsabb), egyébként nem küldjük.
            self.think = False if "thinking" in capabilities else None

        log(
            "INDÍTÁS",
            f"Modell elérhető: {self.profile.name} "
            f"(think={self.think}, options={self.profile.options})",
        )

    def process(self, email: EmailMessage) -> BaseModel:
        """Feldolgoz egy levelet; hibás válasz esetén max_retries-szor újrapróbálja."""
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"Elemezd az alábbi panaszlevelet és nyerd ki az adatokat:\n\n"
                f"{email.content}",
            },
        ]

        for attempt in range(1, self.max_retries + 2):
            log("FELDOLGOZÁS", f"  Ollama hívás ({attempt}. próbálkozás)...")
            start = time.perf_counter()
            content = self._chat(messages)
            elapsed = time.perf_counter() - start
            log("FELDOLGOZÁS", f"  Válasz megérkezett ({elapsed:.1f} s, {len(content)} karakter)")

            try:
                result = self.output_model.model_validate_json(content)
                log("VALIDÁCIÓ", "  A válasz megfelel a sémának")
                return result
            except ValidationError as exc:
                log("VALIDÁCIÓ", f"  Hibás válasz: {exc.error_count()} hiba")
                for err in exc.errors():
                    loc = ".".join(str(p) for p in err["loc"])
                    log("VALIDÁCIÓ", f"    - {loc}: {err['msg']}")
                if attempt > self.max_retries:
                    raise EmailProcessingError(
                        f"A válasz {attempt} próbálkozás után sem valid"
                    ) from exc
                # Visszaküldjük a hibát a modellnek javításra
                messages += [
                    {"role": "assistant", "content": content},
                    {
                        "role": "user",
                        "content": "A válaszod nem felel meg a sémának. Hibák:\n"
                        f"{exc}\nJavítsd ki, és add meg újra a teljes JSON-t.",
                    },
                ]

        raise EmailProcessingError("Váratlan állapot")  # pragma: no cover

    def _chat(self, messages: list[dict]) -> str:
        kwargs = {}
        if self.think is not None:
            kwargs["think"] = self.think
        try:
            response = self.client.chat(
                model=self.profile.name,
                messages=messages,
                format=self.json_schema,  # strukturált kimenet kényszerítése
                options=self.profile.options,
                **kwargs,
            )
        except ResponseError as exc:
            raise EmailProcessingError(f"Ollama hiba: {exc}") from exc
        return response.message.content or ""
