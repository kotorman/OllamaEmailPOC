"""Egyszerű, print alapú naplózás fázisjelöléssel és időbélyeggel."""

from datetime import datetime


def log(phase: str, message: str) -> None:
    """Kiír egy naplósort: [ÓÓ:PP:MM] [FÁZIS] üzenet."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [{phase}] {message}", flush=True)
