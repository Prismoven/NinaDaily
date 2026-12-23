"""LLM 视频分类 — 判断视频是否为用心创作/随意发布/搬运/无关."""

from __future__ import annotations

import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from nina_daily.model_provider import NinaModelProvider

# ── Prompt ───────────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """你是一个专业的同人创作鉴赏家，需要判断一个作品是创作者用心做的同人作品，还是随意发布的社交媒体视频，或是搬运内容，或者与东方project无关。

判断标准：

<a> 用心创作的同人作品
核心特征：
   - 标题：通常包含作品名称、角色名、创作类型（如"手书"、"MMD"、"翻唱"、"配音"等）
   - 描述：详细的创作说明、灵感来源、制作过程、感谢名单
   - 标签：包含原作标签、角色标签、创作类型标签
   - 时长：通常较长（音乐作品3-5分钟，动画/手书1-10分钟）

<b> 随意发布的视频
核心特征：
   - 标题：简单随意，可能包含表情符号
   - 描述：简短或空白，请将所有的游戏录像归为此类
   - 标签：很少或没有，如果包含stg、射击游戏、东方归言录等标签，可能只是一段随意处理的游戏录像
   - 时长：通常较短（几秒到一两分钟）

<c> 搬运/转载内容
核心特征：
   - 标题：可能包含"搬运"、"转载"、"YouTube"等字样
   - 描述：说明来源，或者包含外文；注意如果包含Youtube、niconico、tiktok、x.com等字样，说明是搬运视频

<d> 与东方Project无关
核心特征：
   - 标题、描述、标签中不包含任何东方project相关的元素
   - 如果视频内容与其他游戏、动漫或主题相关，且没有东方project的关联
"""

_USER_PROMPT_TEMPLATE = """请根据以下信息进行判断：

标题：{title}
描述：{description}
标签：{tag}
时长：{duration}秒

注意：只需要回复"<a>"、"<b>"、"<c>"或"<d>"，不要有其他内容。"""

_CLASS_MAP = {"success": "success", "skip": "skip", "failed": "failed"}


def classify_videos(
    videos: list[dict[str, Any]],
    provider: NinaModelProvider,
    black_list: list[str],
    concurrency: int = 5,
    temperature: float = 0.8,
    result_full_path: Path | None = None,
) -> dict[int, str]:
    """分类视频列表，返回 {aid: tag} 字典。

    tag 为 "<a>" / "<b>" / "<c>" / "<d>"。
    黑名单作者自动标记为 "<skip>"，不计入结果。
    """
    black_set = {name.strip().lower() for name in black_list if name.strip()}

    # 加载已有全量结果
    result_full: dict[str, str] = {}
    if result_full_path and result_full_path.exists():
        try:
            result_full = json.loads(result_full_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            result_full = {}

    result_dict: dict[int, str] = {}
    processed = 0
    skipped = 0
    failed = 0
    tag_counts: dict[str, int] = {"<a>": 0, "<b>": 0, "<c>": 0, "<d>": 0, "<skip>": 0}
    lock = threading.Lock()

    def classify_one(entry: dict[str, Any]) -> tuple[str, int, str]:
        author = str(entry.get("author", ""))
        aid = int(entry.get("aid", 0))

        if author.lower() in black_set:
            return ("skip", aid, "<skip>")

        if result_full.get(str(aid)) in ('<a>', '<b>', '<c>', '<d>'):
            return ('success', aid, result_full[str(aid)])

        title = str(entry.get("title", ""))
        description = str(entry.get("description", "")) or "无描述"
        tag = str(entry.get("tag", "")) or "无标签"
        duration = entry.get("duration", "0")
        # duration from B站 may be in "MM:SS" format
        if isinstance(duration, str) and ":" in duration:
            parts = duration.split(":")
            duration = int(parts[0]) * 60 + int(parts[1])

        prompt = _USER_PROMPT_TEMPLATE.format(
            title=title,
            description=description,
            tag=tag,
            duration=duration,
        )

        for retry in range(3):
            try:
                answer = provider.chat_completion(
                    system_prompt=_SYSTEM_PROMPT,
                    user_message=prompt,
                    temperature=temperature,
                    max_tokens=16,
                )
            except Exception:
                if retry == 2:
                    return ("failed", aid, f"API error for aid={aid}")
                continue

            match = re.search(r"<?([abcd])>?", answer, re.IGNORECASE)
            if match:
                tag_letter = match.group(1).lower()
                return ("success", aid, f"<{tag_letter}>")

            if retry < 2:
                continue
            return ("failed", aid, f"invalid answer for aid={aid}: {answer[:100]}")

        return ("failed", aid, "unknown error")

    print(f"[classifier] starting with concurrency={concurrency}, total={len(videos)}")
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        future_to_entry = {executor.submit(classify_one, e): e for e in videos}
        for future in as_completed(future_to_entry):
            status, aid, answer = future.result()

            with lock:
                if status == "success":
                    result_dict[aid] = answer
                    result_full[str(aid)] = answer
                    processed += 1
                    tag_counts[answer] = tag_counts.get(answer, 0) + 1
                elif status == "skip":
                    result_full[str(aid)] = "skipped"
                    skipped += 1
                else:
                    failed += 1

            if (processed + skipped + failed) % 10 == 0:
                print(
                    f"[classifier] progress: "
                    f"done={processed}+{skipped}+{failed}/{len(videos)} "
                    f"a={tag_counts.get('<a>',0)} b={tag_counts.get('<b>',0)} "
                    f"c={tag_counts.get('<c>',0)} d={tag_counts.get('<d>',0)}"
                )

    print(
        f"[classifier] done: success={processed} skip={skipped} failed={failed} "
        f"a={tag_counts.get('<a>',0)} b={tag_counts.get('<b>',0)} "
        f"c={tag_counts.get('<c>',0)} d={tag_counts.get('<d>',0)}"
    )

    # 按 aid 排序
    result_dict = dict(sorted(result_dict.items(), key=lambda x: x[0]))
    result_full = dict(sorted(result_full.items(), key=lambda x: int(x[0])))

    if result_full_path:
        result_full_path.write_text(
            json.dumps(result_full, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    return result_dict
