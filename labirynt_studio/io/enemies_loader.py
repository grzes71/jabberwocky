"""Wczytywanie listy przeciwników z pliku sprite'ów (Sprite Studio)."""

import json
from pathlib import Path
from typing import Dict, Union

EnemyId = Union[int, str]


class EnemiesLibrary:
    def __init__(self):
        self.names: Dict[EnemyId, str] = {}  # ID sprite'a -> nazwa do wyświetlenia

    def load(self, path: Union[str, Path]) -> bool:
        self.names = {}
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            self.names = {s["id"]: str(s.get("description") or s["id"]) for s in data["sprites"]}
            return True
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return False

    def name_of(self, enemy_id: EnemyId) -> str:
        return self.names.get(enemy_id, f"nieznany: {enemy_id}")
