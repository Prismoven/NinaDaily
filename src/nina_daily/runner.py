"""Main runner — orchestrates B站 fetch → LLM classify → HTML render."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from nina_daily.classifier import classify_videos
from nina_daily.config import load_ninadaily_config
from nina_daily.fetcher import fetch_new_videos, filter_touhou_videos, save_fetch_cache, validate_login
from nina_daily.model_provider import NinaModelProvider, load_profile
from nina_daily.renderer import render_report


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)


def run(service_root: Path) -> int:
    config = load_ninadaily_config(service_root)
    # ── Resolve paths ───────────────────────────────────────────
    cache_dir = service_root / config.cache_dir
    reports_dir = service_root / "data" / "reports"
    history_dir = service_root / config.history_dir
    archive_path = cache_dir / "ba_valid_projects_full.json"
    result_full_path = cache_dir / "bb_llm_result_full.json"
    result_cache_path = cache_dir / "bb_llm_result_cache.json"

    cn_tz = timezone(timedelta(hours=8))
    date_str = datetime.now(cn_tz).strftime("%Y-%m-%d")

    snapshot_path = service_root / 'data' / 'news-inputs' / (date_str + '.json')
    if snapshot_path.exists():
        snapshot = json.loads(snapshot_path.read_text(encoding='utf-8'))
        if snapshot.get('classified'):
            render_report(result_dict={int(k): v for k, v in snapshot['classifications'].items()},
                          videos=snapshot['videos'], date_str=date_str, reports_dir=reports_dir)
            return 0

    # Ensure directories
    cache_dir.mkdir(parents=True, exist_ok=True)
    history_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    # ── Phase 1: Load model ─────────────────────────────────────
    selected = load_profile()
    if not selected.api_key or not selected.model or not selected.base_url:
        print("Configure NINADAILY_API_KEY, NINADAILY_MODEL and NINADAILY_BASE_URL in .env")
        return 1
    provider = NinaModelProvider(selected)

    # ── Phase 2: Fetch ──────────────────────────────────────────
    print("[nina-daily] Phase 1: Fetching B站 videos...", flush=True)
    if not config.sessdata:
        print("[nina-daily] ERROR: NINADAILY_SESSDATA not set", flush=True)
        return 1

    try:
        validate_login(config.sessdata, config.browser_cookies, config.browser_user_agent)
        raw_videos = fetch_new_videos(
            sessdata=config.sessdata,
            keyword=config.keyword,
            search_pages=config.search_pages,
            page_size=config.page_size,
            browser_cookies=config.browser_cookies,
            browser_user_agent=config.browser_user_agent,
        )
    except Exception as exc:
        print(f"[nina-daily] ERROR fetching videos: {type(exc).__name__}", flush=True)
        return 1

    print(f"[nina-daily] raw fetched: {len(raw_videos)}", flush=True)

    # 加载已归档 aid
    archived_aids: set[int] = set()
    if archive_path.exists():
        try:
            archived = json.loads(archive_path.read_text(encoding="utf-8"))
            archived_aids = {int(e["aid"]) for e in archived if "aid" in e}
        except (OSError, json.JSONDecodeError):
            pass

    valid_videos = filter_touhou_videos(raw_videos, archived_aids)
    if snapshot_path.exists():
        # Resume interrupted classification even if the fetch archive already contains the IDs.
        valid_videos = json.loads(snapshot_path.read_text(encoding='utf-8'))['videos']
    atomic_json(snapshot_path, dict(videos=valid_videos, classified=False))
    print(f"[nina-daily] valid touhou videos: {len(valid_videos)}", flush=True)

    # 检查是否有新视频
    if not valid_videos:
        print("[nina-daily] no new videos found, skipping classification", flush=True)
        # 仍然生成报告（使用上一篇的分类结果）
        return _render_existing_report(
            result_cache_path, archive_path, date_str, reports_dir
        )

    save_fetch_cache(cache_dir, valid_videos, archive_path)

    # ── Phase 3: Classify ───────────────────────────────────────
    print(f"[nina-daily] Phase 2: Classifying {len(valid_videos)} videos...", flush=True)
    try:
        result_dict = classify_videos(
            videos=valid_videos,
            provider=provider,
            black_list=config.black_list,
            concurrency=config.classifier_concurrency,
            temperature=config.classifier_temperature,
            result_full_path=result_full_path,
        )
    except Exception as exc:
        print(f"[nina-daily] ERROR classifying: {type(exc).__name__}", flush=True)
        return 1

    # 保存分类缓存
    result_cache_path.write_text(
        json.dumps(result_dict, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Persist today's exact candidates separately from rolling classification caches.
    complete = all(int(v['aid']) in result_dict or
                   str(v.get('author', '')).lower() in {a.strip().lower() for a in config.black_list}
                   for v in valid_videos)
    if not complete:
        print('[nina-daily] incomplete classification; retain input for retry', flush=True)
        return 1
    atomic_json(snapshot_path, dict(videos=valid_videos, classifications=result_dict, classified=True))

    # ── Phase 4: Render ─────────────────────────────────────────
    print("[nina-daily] Phase 3: Rendering HTML report...", flush=True)
    render_report(
        result_dict=result_dict,
        videos=valid_videos,
        date_str=date_str,
        reports_dir=reports_dir,
    )

    print("[nina-daily] === run complete ===", flush=True)
    return 0


def _render_existing_report(
    result_cache_path: Path,
    archive_path: Path,
    date_str: str,
    reports_dir: Path,
) -> int:
    """当没有新视频时，用上次的分类结果重新渲染报告."""
    if not result_cache_path.exists():
        print("[nina-daily] no cached result, skipping report", flush=True)
        return 0

    try:
        result_dict = json.loads(result_cache_path.read_text(encoding="utf-8"))
        # 转换 key 为 int
        result_dict = {int(k): v for k, v in result_dict.items()}
    except (OSError, json.JSONDecodeError):
        print("[nina-daily] failed to load cached result", flush=True)
        return 0

    # 加载原始视频数据
    videos: list = []
    if archive_path.exists():
        try:
            videos = json.loads(archive_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass

    print(f"[nina-daily] re-rendering with {len(result_dict)} cached results", flush=True)
    render_report(
        result_dict=result_dict,
        videos=videos,
        date_str=date_str,
        reports_dir=reports_dir,
    )
    return 0
