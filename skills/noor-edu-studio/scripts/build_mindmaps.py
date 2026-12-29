"""Build interactive Curriculum & Unit Mind Maps (site/<slug>/mindmaps/) for any Noor Edu Studio book.

Extracts:
  - Units, hues, book title, lang/dir, theme CSS vars from site/<slug>/index.html
  - Terms, laws, comparisons, and whyList from every site/<slug>/chNN/index.html (BOOK_STUDY/SCI_STUDY.register)
  - Exam traps (type === 'trap') from site/<slug>/stickers/stickers-data.js if present

Outputs:
  - mindmaps/mindmap-kit.css
  - mindmaps/mindmap-kit.js
  - mindmaps/mindmap-data.js
  - mindmaps/index.html

Usage:
  python build_mindmaps.py --site-dir "e:\\antigravity_workspace\\papermorph-books\\site\\math-prep2-t1"
"""
import argparse
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys


def eval_js_expr(js_code: str, prefix: str = ""):
    runner = r"""
const fs = require('fs');
const vm = require('vm');
const payload = JSON.parse(fs.readFileSync(0, 'utf8'));
const sandbox = {
  console,
  window: {},
  Contents: { book: (cfg) => cfg },
};
vm.createContext(sandbox);
if (payload.prefix) vm.runInContext(payload.prefix, sandbox);
const result = vm.runInContext(payload.code, sandbox);
process.stdout.write(JSON.stringify(result));
"""
    proc = subprocess.run(
        ["node", "-e", runner],
        input=json.dumps({"prefix": prefix, "code": js_code}),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Node eval failed:\n{proc.stderr}\nCode head: {js_code[:200]}")
    return json.loads(proc.stdout)


def extract_balanced_object(text: str, marker_regex: str, label: str):
    m = re.search(marker_regex, text)
    if not m:
        raise ValueError(f"{label}: marker /{marker_regex}/ not found")
    start = text.find("{", m.end() - 1)
    if start < 0:
        raise ValueError(f"{label}: opening '{{' not found after marker")
    depth = 0
    in_str = None
    esc = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == in_str:
                in_str = None
            continue
        if ch in ("'", '"', "`"):
            in_str = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    raise ValueError(f"{label}: unbalanced braces")


def normalize_entry(kind: str, raw):
    if isinstance(raw, dict):
        return {
            "title": str(raw.get("title") or raw.get("front") or raw.get("term") or "").strip(),
            "sub": str(raw.get("sub") or raw.get("formula") or raw.get("en") or "").strip(),
            "detail": str(raw.get("detail") or raw.get("back") or raw.get("desc") or "").strip(),
        }
    if isinstance(raw, (list, tuple)):
        if kind == "terms":
            title = str(raw[0]).strip() if len(raw) > 0 else ""
            sub = str(raw[1]).strip() if len(raw) > 1 else ""
            detail = str(raw[2]).strip() if len(raw) > 2 else ""
            return {"title": title, "sub": sub, "detail": detail}
        if kind == "laws":
            title = str(raw[0]).strip() if len(raw) > 0 else ""
            sub = str(raw[1]).strip() if len(raw) > 1 else ""
            detail = str(raw[2]).strip() if len(raw) > 2 else ""
            return {"title": title, "sub": sub, "detail": detail}
        if kind == "why":
            title = str(raw[0]).strip() if len(raw) > 0 else ""
            detail = str(raw[1]).strip() if len(raw) > 1 else ""
            return {"title": title, "sub": "", "detail": detail}
        if kind == "comparisons":
            title = str(raw[0]).strip() if len(raw) > 0 else ""
            rest = " | ".join(str(x).strip() for x in raw[1:] if str(x).strip())
            return {"title": title, "sub": "", "detail": rest}
    return {"title": str(raw).strip(), "sub": "", "detail": ""}


def extract_css_var(text: str, name: str, default: str):
    m = re.search(rf"--{re.escape(name)}\s*:\s*([^;]+);", text)
    return m.group(1).strip() if m else default


def main():
    ap = argparse.ArgumentParser(description="Build interactive Mind Maps for a Noor Edu Studio book")
    ap.add_argument("--site-dir", required=True, help="Path to site/<slug>")
    ap.add_argument("--out-dir", default="", help="Output directory (default: <site-dir>/mindmaps)")
    ap.add_argument("--templates-dir", default="", help="Templates directory containing mindmap-kit.{css,js}")
    args = ap.parse_args()

    site_dir = pathlib.Path(args.site_dir).resolve()
    if not site_dir.exists():
        raise FileNotFoundError(f"site-dir not found: {site_dir}")

    slug = site_dir.name
    out_dir = pathlib.Path(args.out_dir).resolve() if args.out_dir else (site_dir / "mindmaps")
    tpl_dir = (
        pathlib.Path(args.templates_dir).resolve()
        if args.templates_dir
        else (pathlib.Path(__file__).resolve().parent.parent / "templates")
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    index_html = (site_dir / "index.html").read_text(encoding="utf-8")
    lang_m = re.search(r'<html[^>]*\blang=["\']([^"\']+)["\']', index_html, re.I)
    dir_m = re.search(r'<html[^>]*\bdir=["\']([^"\']+)["\']', index_html, re.I)
    title_m = re.search(r"<title>(.*?)</title>", index_html, re.S | re.I)
    icon_m = re.search(r'<link[^>]+rel=["\']icon["\'][^>]*>', index_html, re.I)

    lang = (lang_m.group(1).lower()[:2] if lang_m else "ar")
    direction = (dir_m.group(1).lower() if dir_m else ("ltr" if lang == "en" else "rtl"))
    book_title = html.unescape(title_m.group(1).strip()) if title_m else slug
    icon_tag = icon_m.group(0) if icon_m else ""

    cfg_obj_str = extract_balanced_object(index_html, r"Contents\.book\s*\(", f"{slug}/index.html")
    book_cfg = eval_js_expr(f"({cfg_obj_str})")
    raw_units = book_cfg.get("units") or []
    hues = book_cfg.get("hues") or ["#38bdf8", "#f59e0b", "#34d399", "#a78bfa", "#fb7185", "#22d3ee"]

    # Load exam traps from stickers-data.js if available
    traps_by_ch = {}
    stickers_file = site_dir / "stickers" / "stickers-data.js"
    if stickers_file.exists():
        st_code = stickers_file.read_text(encoding="utf-8")
        st_data = eval_js_expr(f"{st_code}; window.STICKERS_DATA;")
        for s in st_data.get("stickers") or []:
            if s.get("type") == "trap":
                cid = s.get("chapterId") or ""
                traps_by_ch.setdefault(cid, []).append({
                    "title": str(s.get("front") or "").strip(),
                    "sub": "",
                    "detail": str(s.get("back") or "").strip(),
                })

    units = []
    chapters = []
    ch_counter = 0
    total_items = 0

    for u_idx, u_pair in enumerate(raw_units, start=1):
        u_title = str(u_pair[0]).strip()
        u_lessons = u_pair[1] or []
        u_color = str(hues[(u_idx - 1) % len(hues)])
        u_obj = {"unit": u_idx, "title": u_title, "color": u_color, "chapters": []}

        for les in u_lessons:
            ch_counter += 1
            ch_id = f"ch{ch_counter:02d}"
            les_title = str(les[0]).strip() if isinstance(les, (list, tuple)) else str(les).strip()
            ch_file = site_dir / ch_id / "index.html"
            terms, laws, why, traps = [], [], [], list(traps_by_ch.get(ch_id, []))
            subtitle = ""

            if ch_file.exists():
                ch_html = ch_file.read_text(encoding="utf-8")
                obj_str = extract_balanced_object(
                    ch_html,
                    r"(?:BOOK_STUDY|SCI_STUDY)\.register\s*\(",
                    f"{slug}/{ch_id}/index.html",
                )
                study = eval_js_expr(f"({obj_str})")
                subtitle = str(study.get("subtitle") or "").strip()
                terms = [normalize_entry("terms", x) for x in (study.get("terms") or [])]
                laws = [normalize_entry("laws", x) for x in (study.get("laws") or [])]
                why = [normalize_entry("why", x) for x in (study.get("whyList") or [])]
                for cmp_item in (study.get("comparisons") or []):
                    if isinstance(cmp_item, dict):
                        c_title = str(cmp_item.get("title") or "").strip()
                        c_headers = cmp_item.get("headers") or []
                        c_rows = cmp_item.get("rows") or []
                        summary = ""
                        if c_rows:
                            preview = [", ".join(str(v) for v in r[:3]) for r in c_rows[:2]]
                            summary = " | ".join(preview)
                        why.append({
                            "title": c_title or ("Comparison" if lang == "en" else "مقارنة"),
                            "sub": " ↔ ".join(str(h) for h in c_headers[1:]) if len(c_headers) > 1 else "",
                            "detail": summary,
                        })
                    else:
                        why.append(normalize_entry("comparisons", cmp_item))

            count_here = len(terms) + len(laws) + len(why) + len(traps)
            total_items += count_here
            ch_obj = {
                "chapter": ch_counter,
                "unit": u_idx,
                "chapterId": ch_id,
                "title": les_title,
                "subtitle": subtitle,
                "terms": terms,
                "laws": laws,
                "why": why,
                "traps": traps,
            }
            u_obj["chapters"].append(ch_obj)
            chapters.append({
                "chapter": ch_counter,
                "unit": u_idx,
                "chapterId": ch_id,
                "title": les_title,
                "count": count_here,
            })

        units.append(u_obj)

    payload = {
        "bookSlug": slug,
        "bookTitle": book_title,
        "lang": lang,
        "dir": direction,
        "hasAssessments": (site_dir / "assessments" / "index.html").exists(),
        "hasStickers": (site_dir / "stickers" / "index.html").exists(),
        "totalItems": total_items,
        "units": units,
        "chapters": chapters,
    }

    # Copy templates
    shutil.copy2(tpl_dir / "mindmap-kit.css", out_dir / "mindmap-kit.css")
    shutil.copy2(tpl_dir / "mindmap-kit.js", out_dir / "mindmap-kit.js")

    # Write data file
    data_js = (
        "// Auto-generated by Noor Edu Studio build_mindmaps.py — do not edit manually.\n"
        "window.MINDMAP_DATA = "
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + ";\n"
    )
    (out_dir / "mindmap-data.js").write_text(data_js, encoding="utf-8")

    # Theme overrides matching book
    page_bg = extract_css_var(index_html, "page", "#0b111d")
    board_bg = extract_css_var(index_html, "board", "#101726")
    panel_bg = extract_css_var(index_html, "panel", "#151f33")
    edge_c = extract_css_var(index_html, "edge", "#2a3c5c")
    quiz_c = extract_css_var(index_html, "quiz", "#38bdf8")
    task_c = extract_css_var(index_html, "task", "#f59e0b")
    good_c = extract_css_var(index_html, "good", "#34d399")

    page_title = (
        f"Mind Maps — {book_title}" if lang == "en" else f"الخرائط الذهنية — {book_title}"
    )
    page_desc = (
        f"Interactive curriculum and unit mind maps for {book_title} with recall mode, search, print and PNG/SVG export."
        if lang == "en"
        else f"خرائط ذهنية تفاعلية للمنهج والوحدات لكتاب {book_title} مع وضع التسميع الذاتي والبحث والطباعة وتصدير PNG/SVG."
    )

    page_html = f"""<!doctype html>
<html lang="{html.escape(lang)}" dir="{html.escape(direction)}" data-book-slug="{html.escape(slug)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page_title)}</title>
<meta name="description" content="{html.escape(page_desc)}">
{icon_tag}
<link rel="stylesheet" href="mindmap-kit.css">
<style>
:root {{
  --mm-bg: {page_bg};
  --mm-board: {board_bg};
  --mm-panel: {panel_bg};
  --mm-edge: {edge_c};
  --mm-accent: {quiz_c};
  --mm-warn: {task_c};
  --mm-good: {good_c};
}}
</style>
</head>
<body>
<div id="mindmapRoot"></div>
<script src="mindmap-data.js"></script>
<script src="mindmap-kit.js"></script>
<script>
  NOOR_MINDMAP.mount(window.MINDMAP_DATA, document.getElementById('mindmapRoot'));
</script>
</body>
</html>
"""
    (out_dir / "index.html").write_text(page_html, encoding="utf-8")
    print(f"MINDMAP_BUILT: {slug} | {len(units)} units | {len(chapters)} chapters | {total_items} items")
    return 0


if __name__ == "__main__":
    sys.exit(main())
