"""HTML 报告渲染 — 生成 Bilibili东方日推 交互式页面."""

from __future__ import annotations

import html as html_mod
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

# ── HTML 模板（压缩后 200 行核心）────────────────────────────────────────────

_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta name="referrer" content="no-referrer">
<meta name="referrer" content="no-referrer">
<title>Bilibili东方日推</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);min-height:100vh;padding:20px}}
.container{{max-width:1400px;margin:0 auto}}
h1{{text-align:center;color:#fff;margin-bottom:10px;font-size:2.5em;text-shadow:2px 2px 4px rgba(0,0,0,0.3)}}
.generated-time{{text-align:center;color:rgba(255,255,255,0.8);margin-bottom:30px;font-size:1em}}
.tabs{{display:flex;justify-content:center;gap:10px;margin-bottom:20px;flex-wrap:wrap}}
.tab-button{{padding:15px 30px;font-size:1.2em;font-weight:bold;border:none;border-radius:10px;cursor:pointer;transition:all .3s;color:#fff;box-shadow:0 4px 6px rgba(0,0,0,0.1)}}
.tab-button:hover{{transform:translateY(-2px);box-shadow:0 6px 12px rgba(0,0,0,0.15)}}
.tab-button.active{{transform:translateY(-4px);box-shadow:0 8px 16px rgba(0,0,0,0.2)}}
.tab-a{{background:linear-gradient(135deg,#43e97b 0%,#38f9d7 100%)}}
.tab-b{{background:linear-gradient(135deg,#fa709a 0%,#fee140 100%)}}
.tab-c{{background:linear-gradient(135deg,#667eea 0%,#764ba2 100%)}}
.tab-d{{background:linear-gradient(135deg,#9c88ff 0%,#6c5ce7 100%)}}
.tag-stats{{background:rgba(255,255,255,0.95);border-radius:10px;padding:20px;margin-bottom:20px;box-shadow:0 4px 15px rgba(0,0,0,0.1)}}
.tag-stats h3{{margin-bottom:15px;color:#333;font-size:1.2em}}
.tag-cloud{{display:flex;flex-wrap:wrap;gap:10px;align-items:center}}
.stat-tag{{display:inline-block;background:#e1f5fe;color:#0288d1;padding:5px 12px;border-radius:20px;font-size:.9em;cursor:pointer;transition:all .2s;border:1px solid transparent}}
.stat-tag:hover{{background:#0288d1;color:#fff;transform:scale(1.05)}}
.stat-tag.active{{background:#0288d1;color:#fff;border-color:#01579b}}
.tag-count{{font-size:.8em;margin-left:5px;color:inherit;opacity:.8}}
.clear-tag-btn{{background:#ff6b6b;color:#fff;border:none;padding:5px 15px;border-radius:20px;cursor:pointer;font-size:.9em;transition:background .2s}}
.clear-tag-btn:hover{{background:#ff5252}}
.video-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px;padding:10px;min-height:400px}}
.video-card{{background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 4px 15px rgba(0,0,0,0.1);transition:transform .3s,box-shadow .3s;cursor:pointer}}
.video-card:hover{{transform:translateY(-5px);box-shadow:0 8px 25px rgba(0,0,0,0.2)}}
.video-thumbnail{{position:relative;width:100%;height:180px;overflow:hidden;background:#f0f0f0}}
.video-thumbnail img{{width:100%;height:100%;object-fit:cover;transition:transform .3s}}
.video-card:hover .video-thumbnail img{{transform:scale(1.05)}}
.video-duration{{position:absolute;bottom:10px;right:10px;background:rgba(0,0,0,0.8);color:#fff;padding:4px 8px;border-radius:4px;font-size:.85em;font-weight:bold}}
.video-info{{padding:15px}}
.video-title{{font-size:1.1em;font-weight:bold;margin-bottom:10px;line-height:1.4;height:3em;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}}
.video-title a{{color:#2c3e50;text-decoration:none}}
.video-title a:hover{{color:#3498db}}
.video-stats{{display:flex;gap:15px;margin:8px 0;font-size:.85em;color:#666}}
.video-description{{background:#f8f9fa;padding:10px;border-radius:5px;margin:10px 0;font-size:.9em;color:#555;max-height:60px;overflow-y:auto;border-left:3px solid #3498db;line-height:1.4}}
.video-tags{{margin:10px 0;max-height:60px;overflow-y:auto}}
.tag{{display:inline-block;background:#e1f5fe;color:#0288d1;padding:2px 8px;border-radius:12px;font-size:.75em;margin-right:5px;margin-bottom:5px;max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.video-meta{{display:flex;align-items:center;gap:10px;margin-top:10px;padding-top:10px;border-top:1px solid #eee;color:#777;font-size:.85em}}
.author-info{{display:flex;align-items:center;gap:8px;flex:1}}
.author-avatar{{width:24px;height:24px;border-radius:50%;object-fit:cover;border:1px solid #ddd}}
.author{{font-weight:bold;color:#e74c3c;max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.aid{{color:#7f8c8d;font-family:monospace;font-size:.75em;white-space:nowrap}}
.stats-summary{{margin-top:20px;padding:15px;background:rgba(255,255,255,0.95);border-radius:10px;display:flex;justify-content:space-around;flex-wrap:wrap;gap:15px;font-size:1em}}
.stats-summary div{{padding:8px 20px;background:#f8f9fa;border-radius:5px}}
.stats-summary span{{font-weight:bold;color:#2c3e50}}
.no-videos{{text-align:center;color:#999;padding:60px;font-style:italic;grid-column:1/-1;background:rgba(255,255,255,0.5);border-radius:10px}}
::-webkit-scrollbar{{width:8px;height:8px}}
::-webkit-scrollbar-track{{background:#f1f1f1;border-radius:4px}}
::-webkit-scrollbar-thumb{{background:#888;border-radius:4px}}
::-webkit-scrollbar-thumb:hover{{background:#555}}
.export-info{{text-align:center;margin:20px 0;color:#fff;font-size:.9em}}
.export-info a{{color:#fff;text-decoration:underline}}
.active-tag-info{{background:rgba(255,255,255,0.2);padding:8px 15px;border-radius:20px;color:#fff;display:inline-block;margin-bottom:15px}}
@media(max-width:768px){{.tabs{{flex-direction:column;align-items:stretch}}.video-grid{{grid-template-columns:1fr}}.video-meta{{flex-wrap:wrap}}.author-info{{min-width:100%}}}}
</style>
</head>
<body>
<div class="container">
<h1>🎬 Bilibili东方日推</h1>
<div class="generated-time">生成时间：{generated_time}</div>
<div class="tabs">
<button class="tab-button tab-a active" onclick="switchTab('a')">精选创作 <span id="count-a">{count_a}</span></button>
<button class="tab-button tab-b" onclick="switchTab('b')">日常分享 <span id="count-b">{count_b}</span></button>
<button class="tab-button tab-c" onclick="switchTab('c')">转载内容 <span id="count-c">{count_c}</span></button>
<button class="tab-button tab-d" onclick="switchTab('d')">其他内容 <span id="count-d">{count_d}</span></button>
</div>
<div id="tag-stats-a" class="tag-stats" style="display:grid"><h3>📊 热门标签 (点击可筛选)</h3><div class="tag-cloud">{tag_stats_a}<button class="clear-tag-btn" onclick="clearTagFilter('a')">清除筛选</button></div></div>
<div id="tag-stats-b" class="tag-stats" style="display:none"><h3>📊 热门标签 (点击可筛选)</h3><div class="tag-cloud">{tag_stats_b}<button class="clear-tag-btn" onclick="clearTagFilter('b')">清除筛选</button></div></div>
<div id="tag-stats-c" class="tag-stats" style="display:none"><h3>📊 热门标签 (点击可筛选)</h3><div class="tag-cloud">{tag_stats_c}<button class="clear-tag-btn" onclick="clearTagFilter('c')">清除筛选</button></div></div>
<div id="tag-stats-d" class="tag-stats" style="display:none"><h3>📊 热门标签 (点击可筛选)</h3><div class="tag-cloud">{tag_stats_d}<button class="clear-tag-btn" onclick="clearTagFilter('d')">清除筛选</button></div></div>
<div id="active-tag-a" class="active-tag-info" style="display:none">当前筛选标签: <span id="active-tag-name-a"></span></div>
<div id="active-tag-b" class="active-tag-info" style="display:none">当前筛选标签: <span id="active-tag-name-b"></span></div>
<div id="active-tag-c" class="active-tag-info" style="display:none">当前筛选标签: <span id="active-tag-name-c"></span></div>
<div id="active-tag-d" class="active-tag-info" style="display:none">当前筛选标签: <span id="active-tag-name-d"></span></div>
<div id="grid-a" class="video-grid" style="display:grid">{grid_a}</div>
<div id="grid-b" class="video-grid" style="display:none">{grid_b}</div>
<div id="grid-c" class="video-grid" style="display:none">{grid_c}</div>
<div id="grid-d" class="video-grid" style="display:none">{grid_d}</div>
<div class="stats-summary">
<div>✨ 精选创作: <span>{count_a}</span></div>
<div>💫 日常分享: <span>{count_b}</span></div>
<div>📦 转载内容: <span>{count_c}</span></div>
<div>🔮 其他内容: <span>{count_d}</span></div>
<div>📊 总计: <span>{total_count}</span></div>
</div>
<div class="export-info">💡 提示：点击任意视频卡片可跳转到B站原页面 | 图片使用B站官方CDN，实时加载</div>
</div>
<script>
let currentTab='a';
let activeTag={{a:'',b:'',c:'',d:''}};
function switchTab(tabId){{currentTab=tabId;document.querySelectorAll('.tab-button').forEach(b=>b.classList.remove('active'));document.querySelector('.tab-'+tabId).classList.add('active');['a','b','c','d'].forEach(t=>{{document.getElementById('tag-stats-'+t).style.display='none';document.getElementById('grid-'+t).style.display='none'}});document.getElementById('tag-stats-'+tabId).style.display='grid';document.getElementById('grid-'+tabId).style.display='grid';updateActiveTagDisplay();filterByCurrentTag()}}
function filterByTag(tabId,tag){{activeTag[tabId]=activeTag[tabId]===tag?'':tag;document.querySelectorAll('#tag-stats-'+tabId+' .stat-tag').forEach(b=>b.classList.remove('active'));if(activeTag[tabId]){{Array.from(document.querySelectorAll('#tag-stats-'+tabId+' .stat-tag')).find(b=>b.dataset.tag===activeTag[tabId])?.classList.add('active')}}updateActiveTagDisplay();filterByCurrentTag()}}
function clearTagFilter(tabId){{activeTag[tabId]='';document.querySelectorAll('#tag-stats-'+tabId+' .stat-tag').forEach(b=>b.classList.remove('active'));updateActiveTagDisplay();filterByCurrentTag()}}
function updateActiveTagDisplay(){{['a','b','c','d'].forEach(t=>{{document.getElementById('active-tag-'+t).style.display='none'}});if(activeTag[currentTab]){{document.getElementById('active-tag-'+currentTab).style.display='inline-block';document.getElementById('active-tag-name-'+currentTab).textContent=activeTag[currentTab]}}}}
function filterByCurrentTag(){{let tag=activeTag[currentTab];document.querySelectorAll('#grid-'+currentTab+' .video-card').forEach(card=>{{card.style.display=tag&&!card.dataset.tags.includes(tag.toLowerCase())?'none':'block'}})}}
document.addEventListener('DOMContentLoaded',()=>filterByCurrentTag());
</script>
</body>
</html>"""


def _clean_html_text(text: str) -> str:
    """移除 B站 搜索高亮标签，解码 HTML 实体."""
    text = text.replace('<em class="keyword">', '').replace('</em>', '')
    return html_mod.unescape(text)


def _build_video_info(entry: dict[str, Any], aid: str) -> dict[str, Any]:
    """将 B站 原始条目转为渲染用 dict."""
    duration_str = str(entry.get("duration", "0:00"))
    total_seconds = 0
    if isinstance(duration_str, str) and ":" in duration_str:
        parts = duration_str.split(":")
        if len(parts) == 2:
            total_seconds = int(parts[0]) * 60 + int(parts[1])
        elif len(parts) == 3:
            total_seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])

    return {
        "aid": aid,
        "title": _clean_html_text(entry.get("title", "")),
        "description": _clean_html_text(entry.get("description", "")),
        "tag": _clean_html_text(entry.get("tag", "")),
        "author": _clean_html_text(entry.get("author", "")),
        "duration": duration_str,
        "duration_seconds": total_seconds,
        "arcurl": entry.get("arcurl", ""),
        "play": entry.get("play", 0),
        "like": entry.get("like", 0),
        "pubdate": entry.get("pubdate", 0),
        "pic": entry.get("pic", ""),
        "upic": entry.get("upic", ""),
    }


def _tag_stats_html(videos: list[dict[str, Any]], category: str) -> str:
    """生成标签统计 HTML."""
    all_tags: list[str] = []
    for v in videos:
        if v.get("tag"):
            all_tags.extend(t.strip() for t in v["tag"].split(",") if t.strip())
    counts = Counter(all_tags).most_common(20)
    if not counts:
        return '<div class="tag-cloud">暂无标签数据</div>'
    parts: list[str] = []
    for tag, count in counts:
        tag = html_mod.escape(tag, quote=True)
        parts.append(
            f'<span class="stat-tag" data-tag="{tag}" '
            f'onclick="filterByTag(\'{category}\',this.dataset.tag)">'
            f'{tag}<span class="tag-count">({count})</span></span>'
        )
    return "\n".join(parts)


def _video_card_html(video: dict[str, Any], category: str) -> str:
    """生成单个视频卡片 HTML."""
    video = {k: html_mod.escape(str(v), quote=True) for k, v in video.items()}
    tags_html = ""
    if video.get("tag"):
        for t in video["tag"].split(","):
            t = t.strip()
            if t:
                tags_html += f'<span class="tag">{t}</span>'

    desc_html = ""
    if video.get("description"):
        desc_html = f'<div class="video-description">{video["description"]}</div>'

    thumb = video.get("pic", "")
    if thumb and not thumb.startswith("http"):
        thumb = "https:" + thumb if thumb.startswith("//") else thumb
    if not thumb:
        thumb = "https://via.placeholder.com/300x180?text=No+Image"

    avatar = video.get("upic", "")
    if avatar and not avatar.startswith("http"):
        avatar = "https:" + avatar if avatar.startswith("//") else avatar
    if not avatar:
        avatar = "https://via.placeholder.com/24x24?text=U"

    title_escaped = video["title"]
    return f"""<div class="video-card"
 data-title="{title_escaped}"
 data-description="{video['description']}"
 data-author="{video['author']}"
 data-tags="{video['tag']}"
 data-aid="{video['aid']}"
 onclick="window.open('https://www.bilibili.com/video/av{video['aid']}','_blank')">
<div class="video-thumbnail">
<img src="{thumb}" alt="{title_escaped}" loading="lazy" onerror="this.src='https://via.placeholder.com/300x180?text=No+Image'">
<span class="video-duration">{video['duration']}</span>
</div>
<div class="video-info">
<div class="video-title">{video['title']}</div>
<div class="video-stats"><span>▶️ {video['play']}</span><span>❤️ {video['like']}</span></div>
{desc_html}
<div class="video-tags">{tags_html}</div>
<div class="video-meta">
<div class="author-info">
<img src="{avatar}" alt="{video['author']}" class="author-avatar" loading="lazy" onerror="this.src='https://via.placeholder.com/24x24?text=U'">
<span class="author">{video['author']}</span>
</div>
<span class="aid">AID: {video['aid']}</span>
</div>
</div>
</div>"""


def render_report(
    result_dict: dict[int, str],
    videos: list[dict[str, Any]],
    date_str: str,
    reports_dir: Path,
) -> Path:
    """生成 HTML 报告并写入到 data/reports/NinaDaily_{date}.html."""
    # 读取原始视频数据构建索引
    videos_by_aid: dict[str, dict[str, Any]] = {}
    for item in videos:
        aid = str(item.get("aid", ""))
        if aid.isascii() and aid.isdigit():
            videos_by_aid[aid] = _build_video_info(item, aid)

    # 按分类整理
    categorized: dict[str, list[dict[str, Any]]] = {"a": [], "b": [], "c": [], "d": []}
    for aid, tag_str in result_dict.items():
        category = tag_str.strip("<>")
        if category in categorized and str(aid) in videos_by_aid:
            categorized[category].append(videos_by_aid[str(aid)])

    for cat in categorized:
        categorized[cat].sort(key=lambda x: x.get("pubdate", 0), reverse=True)

    counts = {cat: len(categorized[cat]) for cat in "abcd"}
    total = sum(counts.values())

    # 生成各部分 HTML
    grids = {}
    tag_stats = {}
    for cat in "abcd":
        vids = categorized[cat]
        grids[cat] = "\n".join(_video_card_html(v, cat) for v in vids) or (
            '<div class="no-videos">暂无内容</div>'
        )
        tag_stats[cat] = _tag_stats_html(vids, cat)

    generated_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    html = _HTML_TEMPLATE.format(
        generated_time=generated_time,
        count_a=counts["a"],
        count_b=counts["b"],
        count_c=counts["c"],
        count_d=counts["d"],
        total_count=total,
        grid_a=grids["a"],
        grid_b=grids["b"],
        grid_c=grids["c"],
        grid_d=grids["d"],
        tag_stats_a=tag_stats["a"],
        tag_stats_b=tag_stats["b"],
        tag_stats_c=tag_stats["c"],
        tag_stats_d=tag_stats["d"],
    )

    reports_dir.mkdir(parents=True, exist_ok=True)
    output_file = reports_dir / f"NinaDaily_{date_str}.html"

    output_file.write_text(html, encoding="utf-8")
    print(f"[renderer] report saved -> {output_file}")
    return output_file
