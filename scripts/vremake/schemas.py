"""Kiểm tra file trung gian theo JSON Schema trong thư mục schemas/."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import jsonschema

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas"


class SchemaError(ValueError):
    def __init__(self, name: str, path: str, message: str):
        super().__init__(f"[{name}] {path}: {message}")
        self.name, self.path, self.message = name, path, message


@lru_cache(maxsize=None)
def _schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text(encoding="utf-8"))


def validate(obj: dict, name: str) -> None:
    validator = jsonschema.Draft202012Validator(_schema(name))
    errors = sorted(validator.iter_errors(obj), key=lambda e: list(e.absolute_path))
    if errors:
        e = errors[0]
        path = "/".join(str(p) for p in e.absolute_path) or "<root>"
        raise SchemaError(name, path, e.message)


def load(path: Path, name: str) -> dict:
    """Đọc file JSON và kiểm schema."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    validate(data, name)
    return data


def dump(obj: dict, path: Path, name: str) -> None:
    validate(obj, name)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
