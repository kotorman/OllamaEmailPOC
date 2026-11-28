"""Panaszlevelek beolvasása a bemeneti mappából (fájlonként egy levél)."""

from dataclasses import dataclass
from pathlib import Path

from email_poc.logger import log


@dataclass(frozen=True)
class EmailMessage:
    """Egy beolvasott levél."""

    file_name: str
    content: str


def read_emails(input_dir: Path, pattern: str = "*.txt") -> list[EmailMessage]:
    """Beolvassa a mappában lévő leveleket név szerinti sorrendben.

    Az üres fájlokat kihagyja. A fájlokat csak olvassa, nem módosítja.
    """
    if not input_dir.is_dir():
        raise FileNotFoundError(f"A bemeneti mappa nem létezik: {input_dir}")

    files = sorted(input_dir.glob(pattern))
    log("BEOLVASÁS", f"{len(files)} fájl található itt: {input_dir}")

    emails: list[EmailMessage] = []
    for path in files:
        # utf-8-sig: az esetleges BOM-ot is kezeli
        content = path.read_text(encoding="utf-8-sig").strip()
        if not content:
            log("BEOLVASÁS", f"  - {path.name}: üres fájl, kihagyva")
            continue
        emails.append(EmailMessage(file_name=path.name, content=content))
        log("BEOLVASÁS", f"  - {path.name}: {len(content)} karakter")

    return emails
