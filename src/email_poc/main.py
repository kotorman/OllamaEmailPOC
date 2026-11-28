"""Belépési pont: levelek beolvasása -> LLM feldolgozás -> JSON mentés.

Futtatás:
    uv run email-poc
    uv run email-poc --model gemma3:12b
    uv run python -m email_poc.main
"""

import argparse
import sys
import time
from pathlib import Path

from email_poc import config
from email_poc.email_processor import EmailProcessingError, EmailProcessor
from email_poc.email_reader import read_emails
from email_poc.json_writer import save_json
from email_poc.logger import log
from email_poc.models import AutopalyaPotdijPanasz
from email_poc.schema_check import SchemaMismatchError, verify_model_matches_schema


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="email-poc",
        description="Panaszlevelekből iktatható JSON fájlok generálása Ollama LLM-mel.",
    )
    parser.add_argument(
        "--model",
        help=f"Ollama modell neve (alapértelmezés: OLLAMA_MODEL env vagy {config.DEFAULT_MODEL})",
    )
    parser.add_argument("--input", type=Path, default=config.INPUT_DIR, help="Bemeneti mappa")
    parser.add_argument("--output", type=Path, default=config.OUTPUT_DIR, help="Kimeneti mappa")
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> int:
    """A teljes folyamat. Visszatérési érték: 0 = minden sikeres, 1 = volt hiba."""
    total_start = time.perf_counter()
    profile = config.get_model_profile(args.model)

    # --- 1. Indítás és ellenőrzések -------------------------------------------
    log("INDÍTÁS", "Email POC indul")
    log("INDÍTÁS", f"Modell: {profile.name} | Ollama: {config.OLLAMA_HOST}")
    log("INDÍTÁS", f"Bemenet: {args.input} | Kimenet: {args.output}")

    log("INDÍTÁS", f"Pydantic modell ellenőrzése a sémához: {config.SCHEMA_PATH.name}")
    verify_model_matches_schema(AutopalyaPotdijPanasz, config.SCHEMA_PATH)
    log("INDÍTÁS", "A Pydantic modell megfelel a JSON sémának")

    processor = EmailProcessor(
        profile=profile,
        output_model=AutopalyaPotdijPanasz,
        host=config.OLLAMA_HOST,
        max_retries=config.MAX_RETRIES,
    )
    processor.check_model()

    # --- 2. Beolvasás ----------------------------------------------------------
    emails = read_emails(args.input, config.INPUT_GLOB)
    if not emails:
        log("BEOLVASÁS", "Nincs feldolgozandó levél, a program leáll")
        return 0

    # --- 3-4. Feldolgozás és mentés levelenként --------------------------------
    succeeded: list[str] = []
    failed: list[str] = []
    for index, email in enumerate(emails, start=1):
        log("FELDOLGOZÁS", f"({index}/{len(emails)}) {email.file_name}")
        start = time.perf_counter()
        try:
            data = processor.process(email)
            save_json(data, args.output, email.file_name)
            succeeded.append(email.file_name)
            log("FELDOLGOZÁS", f"({index}/{len(emails)}) Kész ({time.perf_counter() - start:.1f} s)")
        except (EmailProcessingError, OSError) as exc:
            failed.append(email.file_name)
            log("HIBA", f"({index}/{len(emails)}) {email.file_name}: {exc}")

    # --- Összegzés -------------------------------------------------------------
    log(
        "ÖSSZEGZÉS",
        f"{len(succeeded)} sikeres, {len(failed)} hibás "
        f"(összesen {time.perf_counter() - total_start:.1f} s)",
    )
    for name in failed:
        log("ÖSSZEGZÉS", f"  Hibás: {name}")
    return 1 if failed else 0


def main() -> None:
    # Windows konzolon is helyesen jelenjenek meg az ékezetes karakterek
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        exit_code = run(parse_args())
    except (SchemaMismatchError, EmailProcessingError, FileNotFoundError) as exc:
        log("HIBA", str(exc))
        exit_code = 2
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
