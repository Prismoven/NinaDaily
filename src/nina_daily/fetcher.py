"""B站视频抓取 — 搜索「东方」并筛选 tag 匹配的 project 条目."""

from __future__ import annotations

import hashlib
import json
import math
import random
import time
import urllib.parse
from functools import reduce
from pathlib import Path
from typing import Any

import requests

# ── WBI 签名 ──────────────────────────────────────────────────

_MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13,
    37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4,
    22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52,
]

_VALID_TAG_NAMES = {"东方", "东方Project", "东方project", "东方PROJECT"}


def _get_mixin_key(orig: str) -> str:
    return reduce(lambda s, i: s + orig[i], _MIXIN_KEY_ENC_TAB, "")[:32]


def _enc_wbi(params: dict, img_key: str, sub_key: str) -> dict:
    mixin_key = _get_mixin_key(img_key + sub_key)
    params["wts"] = round(time.time())
    params = dict(sorted(params.items()))
    params = {
        k: "".join(filter(lambda ch: ch not in "\"'()*", str(v)))
        for k, v in params.items()
    }
    query = urllib.parse.urlencode(params)
    wbi_sign = hashlib.md5((query + mixin_key).encode()).hexdigest()
    params["w_rid"] = wbi_sign
    return params


def _get_wbi_keys(cookies=None, user_agent='') -> tuple[str, str]:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://www.bilibili.com/",
    }
    resp = requests.get(
        "https://api.bilibili.com/x/web-interface/nav",
        headers={**headers, **({'User-Agent': user_agent} if user_agent else {})},
        cookies=cookies or {},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()["data"]["wbi_img"]
    img_key = data["img_url"].rsplit("/", 1)[1].split(".")[0]
    sub_key = data["sub_url"].rsplit("/", 1)[1].split(".")[0]
    return img_key, sub_key


def _get_buvid() -> tuple[str, str]:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://www.bilibili.com/",
    }
    resp = requests.get(
        "https://api.bilibili.com/x/frontend/finger/spi",
        headers=headers,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()["data"]
    return data["b_3"], data["b_4"]


def _request_with_retry(
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
    max_retries: int = 3,
    timeout: int = 15,
) -> requests.Response:
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=timeout)
            return resp
        except requests.exceptions.RequestException:
            if attempt == max_retries - 1:
                raise
            time.sleep(2)


# ── 抓取逻辑 ──────────────────────────────────────────────────

def validate_login(sessdata: str, cookies=None, user_agent='') -> None:
    """Fail explicitly on stale authentication instead of searching anonymously."""
    if not sessdata:
        raise RuntimeError('Bilibili login cookie missing; refresh SESSDATA from the logged-in browser')
    response = requests.get(
        'https://api.bilibili.com/x/web-interface/nav',
        cookies={**(cookies or {}), 'SESSDATA': sessdata},
        headers={'User-Agent': user_agent or 'Mozilla/5.0', 'Referer': 'https://www.bilibili.com/'},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get('code') != 0 or payload.get('data', {}).get('isLogin') is not True:
        raise RuntimeError('Bilibili login cookie expired or invalid; refresh SESSDATA from the logged-in browser')


def fetch_new_videos(
    sessdata: str,
    keyword: str = "东方",
    search_pages: int = 24,
    page_size: int = 42,
    browser_cookies=None,
    browser_user_agent='',
) -> list[dict[str, Any]]:
    """搜索 B站 并返回所有 tag 匹配「东方Project」的视频条目."""

    cookies = dict(browser_cookies or {})
    cookies['SESSDATA'] = sessdata
    if not cookies.get('buvid3'):
        cookies['buvid3'], cookies['buvid4'] = _get_buvid()
    img_key, sub_key = _get_wbi_keys(cookies, browser_user_agent)
    cookie_str = '; '.join(f'{k}={v}' for k, v in cookies.items())
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
        ),
        "Cookie": cookie_str,
        "Referer": "https://search.bilibili.com/",
    }
    if browser_user_agent:
        headers['User-Agent'] = browser_user_agent

    all_videos: list[dict[str, Any]] = []
    actual_pages = search_pages

    for page in range(1, search_pages + 1):
        params: dict[str, Any] = {
            "keyword": keyword,
            "search_type": "video",
            "page": page,
            "order": "pubdate",
            "page_size": page_size,
            "web_roll_page": 1,
        }
        params = _enc_wbi(params, img_key, sub_key)

        resp = _request_with_retry(
            "https://api.bilibili.com/x/web-interface/wbi/search/type",
            params=params,
            headers=headers,
        )

        if resp.status_code != 200:
            raise RuntimeError(f'Bilibili HTTP {resp.status_code} on page {page}')

        data = resp.json()
        if data.get('code') != 0:
            raise RuntimeError(f"Bilibili API code={data.get('code')} on page {page}")
        try:
            api_data = data["data"]
            if isinstance(api_data, dict) and api_data.get('v_voucher'):
                raise RuntimeError('Bilibili verification required (v_voucher); search incomplete')
            num_pages = api_data.get("numPages", search_pages)
            if num_pages != search_pages:
                print(f"[fetcher] page {page}: numPages={num_pages}, adjusting")
                actual_pages = min(actual_pages, int(num_pages))
            result = api_data["result"]
        except (KeyError, TypeError) as exc:
            raise RuntimeError(f'Bilibili malformed response on page {page}') from exc

        if not result:
            print(f"[fetcher] page {page} returned 0 results, stopping")
            break

        all_videos.extend(result)

        if page >= actual_pages:
            break

        time.sleep(random.uniform(1, 3))

    return all_videos


def filter_touhou_videos(
    videos: list[dict[str, Any]],
    archived_aids: set[int],
) -> list[dict[str, Any]]:
    """筛选 tag 含「东方」系列标签的条目，去重 + 去已归档."""
    valid: list[dict[str, Any]] = []
    seen: set[int] = set()

    for entry in videos:
        aid = entry.get("aid")
        if aid is None:
            continue
        aid = int(aid)

        tag = str(entry.get("tag", ""))
        tag_list = [t.strip() for t in tag.split(",")]

        if not any(t in _VALID_TAG_NAMES for t in tag_list):
            continue
        if aid in seen or aid in archived_aids:
            continue

        seen.add(aid)
        valid.append(entry)

    return valid


def save_fetch_cache(
    cache_dir: Path,
    valid_videos: list[dict[str, Any]],
    archive_path: Path,
) -> Path:
    """保存当次抓取缓存并追加到归档."""
    cache_dir.mkdir(parents=True, exist_ok=True)

    cache_path = cache_dir / "ba_valid_projects_cache.json"
    cache_path.write_text(
        json.dumps(valid_videos, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 读取已归档 aid 列表
    archived: list[dict[str, Any]] = []
    archived_aids: set[int] = set()
    if archive_path.exists():
        try:
            archived = json.loads(archive_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            archived = []
        archived_aids = {int(e["aid"]) for e in archived if "aid" in e}

    # 追加新条目
    for v in valid_videos:
        aid = int(v.get("aid", 0))
        if aid and aid not in archived_aids:
            archived.append(v)
            archived_aids.add(aid)

    archived.sort(key=lambda e: int(e.get("aid", 0)), reverse=True)
    archive_path.write_text(
        json.dumps(archived, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return cache_path
