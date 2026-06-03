"""Configuration management for PackIt."""

import json
import os
from dataclasses import dataclass, asdict, field
from typing import List


@dataclass
class Config:
    """PackIt configuration profile."""

    source: str = ""
    destination: str = ""
    prefix: str = "packit"
    granularity: str = "week"  # none, day, week, month, year
    threshold_files: int = 10
    threshold_size_mb: int = 50
    hash_algo: str = "crc32"  # none, crc32, md5, sha256
    inventory_formats: List[str] = field(default_factory=lambda: ["csv", "json"])
    meta_package: bool = False
    dry_run: bool = False
    excludes: List[str] = field(default_factory=lambda: ["*.tmp", "*.bak", "~$*"])

    @classmethod
    def load(cls, path: str = None):
        if path is None:
            path = os.path.join(os.path.expanduser("~"), ".packit.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls(**data)
        return cls()

    def save(self, path: str = None):
        if path is None:
            path = os.path.join(os.path.expanduser("~"), ".packit.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2, ensure_ascii=False)
