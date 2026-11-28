"""Pydantic modellek a schemas/complaint_schema.json alapján.

FONTOS: a séma és a modellek kézzel vannak szinkronban tartva.
Az eltéréseket a schema_check.py indításkor kiszűri.
"""

import re
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value: str) -> str:
    """Egyszerű e-mail formátum ellenőrzés (külső függőség nélkül)."""
    value = value.strip()
    if not _EMAIL_RE.match(value):
        raise ValueError(f"Érvénytelen e-mail cím: {value!r}")
    return value


def _drop_timezone(value: datetime) -> datetime:
    """Időzóna-kezelés nincs: az esetleges időzóna-jelölést (pl. 'Z') eldobjuk."""
    return value.replace(tzinfo=None)


# Időzóna nélküli dátum-idő; a JSON sémában "format": "date-time".
LocalDateTime = Annotated[datetime, AfterValidator(_drop_timezone)]

# A JSON sémában "format": "email"-ként jelenik meg.
Email = Annotated[
    str, AfterValidator(_validate_email), Field(json_schema_extra={"format": "email"})
]


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UgyfelAdatok(_Base):
    """A panaszos magánszemély vagy cég azonosító és kapcsolattartási adatai."""

    ugyfel_tipus: Literal["maganszemely", "ceg"] = Field(
        description="A panaszt benyújtó fél jogi státusza"
    )
    nev: str = Field(description="A magánszemély neve vagy a cég kapcsolattartójának neve")
    cegnev: str | None = Field(
        default=None, description="A cég hivatalos neve (magánszemély esetén null)"
    )
    adoszam: str | None = Field(default=None, description="Céges ügyfél adószáma")
    szuletesi_hely: str | None = None
    szuletesi_ido: date | None = Field(default=None, description="ÉÉÉÉ-HH-NN formátumban")
    cim: str | None = Field(default=None, description="Lakcím vagy székhely")
    email: Email | None = None
    telefonszam: str | None = None


class JarmuAdatok(_Base):
    """Az érintett gépjárműre vonatkozó adatok."""

    helyes_rendszam: str = Field(
        description="A jármű valós forgalmi rendszáma (kötőjel nélkül vagy egységesítve)"
    )
    elirt_rendszam: str | None = Field(
        default=None, description="A matricán szereplő téves rendszám, ha elírás történt"
    )
    dijkategoria: Literal["D1", "D1M", "D2", "B2", "U"] | None = Field(
        default=None, description="A jármű díjkategóriája"
    )
    jarmu_jellege: str | None = Field(
        default=None, description="Pl. személygépkocsi, kisteherautó"
    )


class PotdijAdatok(_Base):
    """A kiszabott büntetés és a kifogásolt úthasználat adatai."""

    ugyiratszam: str = Field(description="Felszólítás iktatószáma vagy hivatkozási száma")
    potdij_osszege_huf: float | None = Field(
        default=None, description="A kiszabott pótdíj összege forintban"
    )
    felszolitas_datuma: date | None = Field(
        default=None, description="A felszólítás kelte vagy kézhezvétele (ÉÉÉÉ-HH-NN)"
    )
    uthasznalat_idopontja: LocalDateTime | None = Field(
        default=None, description="A kifogásolt úthasználat időpontja ISO 8601 formátumban"
    )
    uthasznalat_helyszine: str | None = Field(
        default=None, description="Autópálya száma, kilométerszelvény vagy település"
    )


class MatricaAdatok(_Base):
    """A megvásárolt e-matrica igazolásának részletei."""

    matrica_tipusa: str | None = Field(
        default=None,
        description="Pl. 10 napos országos, éves országos, éves vármegyei (Pest)",
    )
    vasarlas_idopontja: LocalDateTime | None = Field(
        default=None, description="A vásárlás dátuma és órája ISO 8601 formátumban"
    )
    vasarlas_helye_modja: str | None = Field(
        default=None, description="Pl. benzinkút, online (SimplePay)"
    )
    azonosito_szam: str | None = Field(
        default=None,
        description="E-matrica azonosító, nyugtaszám vagy tranzakciós azonosító",
    )


class PanaszMetaadatok(_Base):
    """A panasz jellege és a levél feldolgozását segítő adatok."""

    panasz_oka: Literal[
        "elirt_rendszam",
        "ervenyes_matrica_rendszerhiba",
        "kamera_felismeresi_hiba",
        "kategoria_tevesztes",
        "egyeb",
    ] = Field(description="A panasz kategorizált oka")
    ugyfel_kerese: str = Field(
        description="Mit kér az ügyfél (pl. pótdíj törlése, rendszám átírása)"
    )
    csatolmanyok: list[str] = Field(
        description="A levélben említett mellékletek listája (üres lista, ha nincs melléklet)"
    )
    level_kelte: date | None = Field(
        default=None, description="A panaszlevél megírásának dátuma (ÉÉÉÉ-HH-NN)"
    )
    hangnem: Literal["hivatalos", "ingerult", "semleges"] = Field(
        description="A levél érzelmi töltete a priorizáláshoz"
    )


class AutopalyaPotdijPanasz(_Base):
    """Autópálya-matrica pótdíj fellebbezési panaszlevelekből kinyert strukturált adatok."""

    ugyfel_adatok: UgyfelAdatok
    jarmu_adatok: JarmuAdatok
    potdij_adatok: PotdijAdatok
    matrica_adatok: MatricaAdatok
    panasz_metaadatok: PanaszMetaadatok
