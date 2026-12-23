"""Local configuration for NinaDaily."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class NinaDailyConfig:
    """Runtime configuration for NinaDaily."""

    # B站 API
    sessdata: str = ""
    browser_cookies: dict[str, str] = field(default_factory=dict)
    browser_user_agent: str = ''
    black_list: list[str] = field(default_factory=list)

    # 搜索参数
    keyword: str = "东方"
    search_pages: int = 24
    page_size: int = 42

    # 缓存与输出
    cache_dir: str = "data/cache"
    history_dir: str = "data/newspaper_stack"
    output_file: str = "NinaDaily.html"

    # 分类参数
    classifier_concurrency: int = 5
    classifier_temperature: float = 0.8


def load_ninadaily_config(service_root: Path) -> NinaDailyConfig:
    """Load NinaDaily configuration from env files and defaults."""
    _load_env_file(service_root / ".env")

    black_list_raw = os.environ.get("NINADAILY_BLACK_LIST", "")
    black_list = [name.strip() for name in black_list_raw.split(",") if name.strip()]

    return NinaDailyConfig(
        sessdata=os.environ.get("NINADAILY_SESSDATA", ""),
        black_list=black_list,
    )


def _load_env_file(env_path: Path) -> None:
    """Load KEY=VALUE pairs from a .env file into os.environ (non-overwriting)."""
    if not env_path.exists():
        return
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            os.environ.setdefault(key, value)
