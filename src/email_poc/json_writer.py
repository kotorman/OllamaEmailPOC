"""A kinyert adatok mentése JSON fájlba (levelenként egy fájl)."""

from pathlib import Path

from pydantic import BaseModel

from email_poc.logger import log


def save_json(data: BaseModel, output_dir: Path, source_file_name: str) -> Path:
    """Elmenti az adatot <forrásfájl neve>.json néven. A meglévő fájlt felülírja."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{Path(source_file_name).stem}.json"

    existed = output_path.exists()
    # A Pydantic alapból nem escape-eli az ékezetes karaktereket.
    output_path.write_text(data.model_dump_json(indent=2) + "\n", encoding="utf-8")

    log("MENTÉS", f"{output_path}{' (felülírva)' if existed else ''}")
    return output_path
