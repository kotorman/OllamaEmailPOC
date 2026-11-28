"""Ellenőrzi, hogy a Pydantic modell (models.py) egyezik-e a complaint_schema.json-nel.

Összehasonlított jellemzők mezőnként (rekurzívan):
  - mezőnevek (properties), kötelező mezők (required)
  - típusok (nullable-t is beleértve), formátum (date, date-time, email)
  - enum értékek, tömb elemtípusa
A leírások (description) és címek (title) nem részei az összehasonlításnak.
"""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel


class SchemaMismatchError(Exception):
    """A Pydantic modell és a JSON séma eltér egymástól."""


def _resolve(node: dict, root: dict) -> dict:
    """Feloldja a lokális $ref hivatkozást (pl. #/$defs/UgyfelAdatok)."""
    while "$ref" in node:
        path = node["$ref"].removeprefix("#/").split("/")
        target: Any = root
        for part in path:
            target = target[part]
        node = target
    return node


def _signature(node: dict, root: dict) -> dict:
    """Egy séma-csomópont összehasonlítható, normalizált leírása."""
    node = _resolve(node, root)
    variants = [_resolve(v, root) for v in node.get("anyOf", [])] or [node]

    types: set[str] = set()
    formats: set[str] = set()
    enum: set[Any] = set()
    properties: dict[str, dict] = {}
    required: set[str] = set()
    items: dict | None = None

    for v in variants:
        t = v.get("type")
        if isinstance(t, list):
            types.update(t)
        elif t:
            types.add(t)
        if "format" in v:
            formats.add(v["format"])
        for value in v.get("enum", []):
            if value is None:
                types.add("null")
            else:
                enum.add(value)
        for name, prop in v.get("properties", {}).items():
            properties[name] = _signature(prop, root)
        required.update(v.get("required", []))
        if "items" in v:
            items = _signature(v["items"], root)

    return {
        "types": types,
        "formats": formats,
        "enum": enum,
        "properties": properties,
        "required": required,
        "items": items,
    }


def _compare(expected: dict, actual: dict, path: str, diffs: list[str]) -> None:
    for key in ("types", "formats", "enum", "required"):
        if expected[key] != actual[key]:
            diffs.append(
                f"{path or '<gyökér>'}: eltérő '{key}' - "
                f"séma: {sorted(expected[key], key=str)}, "
                f"modell: {sorted(actual[key], key=str)}"
            )

    exp_props, act_props = expected["properties"], actual["properties"]
    for name in exp_props.keys() - act_props.keys():
        diffs.append(f"{path}.{name}: hiányzik a Pydantic modellből".lstrip("."))
    for name in act_props.keys() - exp_props.keys():
        diffs.append(f"{path}.{name}: nincs benne a JSON sémában".lstrip("."))
    for name in exp_props.keys() & act_props.keys():
        _compare(exp_props[name], act_props[name], f"{path}.{name}".lstrip("."), diffs)

    if expected["items"] or actual["items"]:
        if not (expected["items"] and actual["items"]):
            diffs.append(f"{path}[]: a tömb elemtípusa csak az egyik oldalon van megadva")
        else:
            _compare(expected["items"], actual["items"], f"{path}[]", diffs)


def find_schema_differences(model: type[BaseModel], schema_path: Path) -> list[str]:
    """Visszaadja az eltérések listáját (üres lista = egyezés)."""
    file_schema = json.loads(schema_path.read_text(encoding="utf-8"))
    model_schema = model.model_json_schema()
    diffs: list[str] = []
    _compare(
        _signature(file_schema, file_schema),
        _signature(model_schema, model_schema),
        "",
        diffs,
    )
    return diffs


def verify_model_matches_schema(model: type[BaseModel], schema_path: Path) -> None:
    """SchemaMismatchError-t dob, ha a modell és a séma eltér."""
    diffs = find_schema_differences(model, schema_path)
    if diffs:
        details = "\n  - ".join(diffs)
        raise SchemaMismatchError(
            f"A Pydantic modell eltér a sémától ({schema_path.name}):\n  - {details}"
        )
