#!/usr/bin/env python3
"""
정적 사이트 생성기 — 글(마크다운) + 사진 → 디더링 → HTML

사용법:
    python3 build.py

구조:
    posts/<YYYY-MM-DD-slug>/index.md   글 (머리말 + 본문)
    posts/<YYYY-MM-DD-slug>/*.jpg      그 글에 쓰는 사진 (원본)
    stickers.txt                       NFC 스티커별 입구 설정
    static/style.css                   스타일
    static/voids.js                    태그 페이지의 검은 자리 (꺼진 소자)
    static/nav.js                      목록 버튼이 목록의 보던 자리로 돌아가게
    templates/*.html                   틀
    site/                              결과물 (이 폴더를 그대로 서버에 올림)

필요한 것: Python 3, Pillow, numpy, markdown
    pip install pillow numpy markdown
"""

import hashlib
import html
import os
import re
import shutil
from pathlib import Path
from string import Template

import markdown
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).parent
POSTS = ROOT / "posts"
OUT = ROOT / "site"

# ── 설정 ────────────────────────────────────────────
SITE_TITLE = "사진술"
SITE_TITLE_EN = "Sajinsul"
SITE_DESC = "빛, 물질, 사물, 장치, 지지체, 데이터, 인프라스트럭처에 관한 비정기 기록"
SITE_DESC_EN = "Irregular notes on light, matter, things, apparatus, supports, data, and infrastructure"
AUTHOR = "김익현 Ikhyun Gim"
# 영어 켜기: False면 토글이 숨고 한국어로만 보임. 번역이 준비되면 True로.
ENGLISH = True
SITE_URL = "https://kimkhimgim.github.io"  # 개인 도메인으로 옮기면 바꾸기 (RSS용)

MAX_WIDTH = 960           # 디더링 이미지 최대 가로 픽셀
MAX_HEIGHT = 960          # 세로 사진이 너무 길어지지 않게 최대 세로 픽셀
DITHER = "atkinson"       # "atkinson" 또는 "floyd"
# 이미지 두 색. 검은 인화지 위에 맺힌 점.
INK = (231, 228, 220)     # 점(밝은 부분)
PAPER = (0, 0, 0)         # 바탕: 완전한 검정 = OLED 소자가 꺼진 자리
# 휴대폰에서 디더링할 때 쓰는 회색조 원본의 최대 크기 (긴 변 기준 픽셀)
SOURCE_MAX = 1170
# ────────────────────────────────────────────────────


def tpl(name):
    return Template((ROOT / "templates" / name).read_text(encoding="utf-8"))


def human(n):
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / 1024 / 1024:.2f} MB"


# ── 디더링 ──────────────────────────────────────────
def atkinson(gray):
    a = gray.astype(np.float32)
    h, w = a.shape
    for y in range(h):
        row = a[y]
        for x in range(w):
            old = row[x]
            new = 255.0 if old >= 128 else 0.0
            row[x] = new
            e = (old - new) / 8.0
            if x + 1 < w:
                row[x + 1] += e
            if x + 2 < w:
                row[x + 2] += e
            if y + 1 < h:
                nxt = a[y + 1]
                if x > 0:
                    nxt[x - 1] += e
                nxt[x] += e
                if x + 1 < w:
                    nxt[x + 1] += e
            if y + 2 < h:
                a[y + 2][x] += e
    return a >= 128


def dither(src: Path, dst: Path):
    im = ImageOps.exif_transpose(Image.open(src))  # 휴대폰 사진 회전 정보 반영
    im = im.convert("L")
    scale = min(MAX_WIDTH / im.width, MAX_HEIGHT / im.height, 1)
    if scale < 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    if DITHER == "floyd":
        bits = np.array(im.convert("1", dither=Image.FLOYDSTEINBERG)) > 0
    else:
        bits = atkinson(np.array(im))
    out = Image.fromarray(bits.astype(np.uint8), mode="P")
    out.putpalette(list(PAPER) + list(INK) + [0] * (254 * 3))
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, optimize=True, bits=1)
    return im.size


def gray_source(src: Path, dst: Path):
    """보는 기기에서 그 화면의 화소 수에 맞춰 디더링할 회색조 원본."""
    im = ImageOps.exif_transpose(Image.open(src)).convert("L")
    scale = min(SOURCE_MAX / im.width, SOURCE_MAX / im.height, 1)
    if scale < 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, quality=55, optimize=True, progressive=True)


# ── 이미지 캐시 ─────────────────────────────────────
# 디더링(파이썬 반복문)이 빌드 시간의 대부분이라, 원본 내용 + 설정의 해시로
# .cache/img/ 에 결과를 두고 다시 쓴다. GitHub Actions도 이 폴더를 캐시한다.
CACHE = ROOT / ".cache" / "img"


def cached_images(src_path: Path, dst: Path, gsrc: Path):
    key = hashlib.sha1(src_path.read_bytes() + repr(
        (MAX_WIDTH, MAX_HEIGHT, DITHER, INK, PAPER, SOURCE_MAX)).encode()).hexdigest()
    c_png, c_jpg = CACHE / f"{key}.png", CACHE / f"{key}.g.jpg"
    if not c_png.exists():
        dither(src_path, c_png)
    if not c_jpg.exists():
        gray_source(src_path, c_jpg)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(c_png, dst)
    shutil.copyfile(c_jpg, gsrc)
    return Image.open(c_png).size


# ── 글 읽기 ─────────────────────────────────────────
def parse_post(folder: Path):
    text = (folder / "index.md").read_text(encoding="utf-8")
    meta = {}
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    # 영어 본문은 <!-- en --> 아래에
    parts = re.split(r"^<!--\s*en\s*-->\s*$", text, maxsplit=1, flags=re.M)
    body_ko = parts[0].strip()
    body_en = parts[1].strip() if len(parts) > 1 else ""
    name = folder.name
    date = meta.get("date") or name[:10]
    slug = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", name)
    return {
        "folder": folder,
        "slug": slug,
        "date": date,
        "title": meta.get("title", ""),
        "excerpt": excerpt(body_ko),
        "title_en": meta.get("title_en", ""),
        "tags": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
        "draft": meta.get("draft", "").lower() in ("true", "yes", "1"),
        # 긴 글(작품 스테이트먼트 등): 머리말에 'long: yes'. 목록에 작은 * 표시가 붙는다.
        "long": meta.get("long", "").lower() in ("true", "yes", "1"),
        "body_ko": body_ko,
        "body_en": body_en,
    }


def excerpt(md, n=90):
    """제목 없는 글: 첫 줄을 목록 제목으로 쓴다. 화면 폭에 맞춘 자르기는 CSS가 한다."""
    for line in md.splitlines():
        line = line.strip()
        if not line or line.startswith("!["):
            continue
        line = re.sub(r"\\(.)", r"\1", line).rstrip()
        line = re.sub(r"<(https?://[^>]+)>", r"\1", line)
        return line if len(line) <= n else line[:n].rstrip() + "…"
    imgs = len(re.findall(r"!\[", md))
    return f"이미지 {imgs}장" if imgs else ""


def pager(older, newer):
    """글 끝 이동 막대: 이전 글(더 오래된 글) · 목록 · 다음 글(더 새 글)."""
    def link(q, cls, ko, en, arrow_left):
        if not q:
            return f'<span class="{cls}"></span>'
        d = f'<time>{q["date"].replace("-", ".")}</time>'
        word = bi(ko, en)
        inner = f'← {word}{d}' if arrow_left else f'{word} →{d}'
        return f'<a class="{cls}" href="../{q["slug"]}/index.html">{inner}</a>'
    return ('<nav class="pager" aria-label="글 이동 Post navigation">'
            + link(older, "older", "이전 글", "Previous", True)
            + f'<a class="to-list" href="../../index.html">{bi("목록", "Index")}</a>'
            + link(newer, "newer", "다음 글", "Next", False)
            + '</nav>')


def label(p):
    return p["title"] or p["excerpt"]


IMG_RE = re.compile(r'<img alt="([^"]*)" src="([^"]+)"\s*/?>')


def render_body(md_text, post, out_dir: Path, sizes: dict):
    # 마크다운은 '\<'를 이스케이프로 처리하지 않아 '\'가 그대로 보인다 → 미리 '&lt;'로
    md_text = md_text.replace("\\<", "&lt;")
    raw = markdown.markdown(md_text, extensions=["extra", "sane_lists"])

    def repl(m):
        alt, src = html.unescape(m.group(1)), m.group(2)
        src_path = post["folder"] / src
        if not src_path.exists() or src.startswith("http"):
            return m.group(0)
        stem = Path(src).stem
        dst = out_dir / f"{stem}.png"
        gsrc = out_dir / f"{stem}.g.jpg"
        w, h = cached_images(src_path, dst, gsrc)
        orig, sent = src_path.stat().st_size, gsrc.stat().st_size
        sizes[gsrc] = sent
        a = html.escape(alt)
        cap = f"<span class=\"cap\">{a}</span>" if alt else ""
        meta = (
            f"<span class=\"weight\">{human(orig)} → {human(sent)}"
            f" · <span data-px>{w}×{h}</span></span>"
        )
        # 스크립트가 있으면 canvas에 이 화면의 실제 화소로 디더링,
        # 없으면 미리 디더링해 둔 PNG를 보여 준다.
        return (
            f'</p><figure><canvas class="dither" data-src="{stem}.g.jpg" '
            f'data-w="{w}" data-h="{h}" width="{w}" height="{h}" role="img" aria-label="{a}"></canvas>'
            f'<noscript><img src="{stem}.png" alt="{a}" width="{w}" height="{h}"></noscript>'
            f"<figcaption>{cap}{meta}</figcaption></figure><p>"
        )

    out = IMG_RE.sub(repl, raw)
    return out.replace("<p></p>", "")


# ── 빌드 ────────────────────────────────────────────
def page_weight_fill(path: Path, extra_files):
    """페이지 무게(HTML+CSS+이미지)를 계산해 {{WEIGHT}} 자리에 넣는다."""
    css = (OUT / "style.css").stat().st_size + (OUT / "dither.js").stat().st_size
    imgs = sum(f.stat().st_size for f in extra_files)
    txt = path.read_text(encoding="utf-8")
    est = len(txt.encode("utf-8")) + css + imgs
    txt = txt.replace("{{WEIGHT}}", human(est))
    path.write_text(txt, encoding="utf-8")


def bi(ko, en):
    """한국어/영어 짝. 영어가 없으면 한국어만 (두 모드 모두에서 보임)."""
    if not en:
        return ko
    return f'<span class="ko">{ko}</span><span class="en" lang="en">{en}</span>'


def post_list_by_year(posts, root):
    """연도별로 묶은 목록 + 위쪽 연도 바로가기."""
    years = []
    for p in posts:
        y = p["date"][:4]
        if not years or years[-1][0] != y:
            years.append((y, []))
        years[-1][1].append(p)
    nav = '<nav class="years">' + " ".join(
        f'<a href="#y{y}">{y}</a>' for y, _ in years) + "</nav>"
    body = "".join(
        f'<section class="year" id="y{y}"><h2>{y}</h2>'
        + post_list_html(ps, root, short=True) + "</section>"
        for y, ps in years)
    return nav + body


def post_list_html(posts, root, short=False):
    rows = []
    for p in posts:
        if p["title"]:
            t = bi(html.escape(p["title"]), html.escape(p["title_en"]))
        else:
            t = f'<span class="excerpt">{html.escape(p["excerpt"])}</span>'
        if p["long"]:
            t = '<span class="mark" title="긴 글">*</span>' + t
        rows.append(
            f'<li><a href="{root}p/{p["slug"]}/index.html">'
            f'<time>{(p["date"][5:] if short else p["date"]).replace("-", ".")}</time>'
            f'<span class="t">{t}</span></a></li>'
        )
    return '<ol class="list">' + "\n".join(rows) + "</ol>"


LANG_HEAD = (
    "(function(){var l;try{l=localStorage.getItem('lang')}catch(e){}"
    "if(l!=='ko'&&l!=='en'){l=/^ko/i.test(navigator.language||'')?'ko':'en'}"
    "document.documentElement.dataset.lang=l;document.documentElement.lang=l})();"
)
LANG_TOGGLE = (
    '<nav class="lang-toggle" aria-label="언어 Language">'
    '<button type="button" data-set="ko">한</button><span>/</span>'
    '<button type="button" data-set="en">EN</button></nav>'
)
LANG_FOOT = (
    "<script>document.querySelectorAll('[data-set]').forEach(function(b){b.onclick=function(){"
    "var l=b.dataset.set;document.documentElement.dataset.lang=l;document.documentElement.lang=l;"
    "try{localStorage.setItem('lang',l)}catch(e){}}});</script>"
)


# 휴대폰 브라우저가 예전 스타일·스크립트를 붙들고 있지 않도록
# 파일 내용이 바뀌면 주소 끝의 ?v= 값도 바뀌게 한다.
ASSETS = ("style.css", "dither.js", "voids.js", "nav.js")


def asset_version(name):
    data = (ROOT / "static" / name).read_bytes()
    return hashlib.sha1(data).hexdigest()[:8]


def versioned(page):
    for name in ASSETS:
        page = page.replace(f'{name}"', f'{name}?v={asset_version(name)}"')
    return page


def base(title, body, root):
    return versioned(tpl("base.html").substitute(
        root=root,
        title=html.escape(title),
        site_title=SITE_TITLE,
        site_title_en=SITE_TITLE_EN,
        desc=SITE_DESC,
        body=body,
        author=AUTHOR,
        lang_head=LANG_HEAD if ENGLISH else "",
        toggle=LANG_TOGGLE if ENGLISH else "",
        lang_foot=LANG_FOOT if ENGLISH else "",
    ))


def read_stickers():
    f = ROOT / "stickers.txt"
    out = []
    if not f.exists():
        return out
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        cols = [c.strip() for c in line.split("|")]
        while len(cols) < 5:
            cols.append("")
        code, work, work_en, target, message = cols[:5]
        out.append({"code": code, "work": work, "work_en": work_en,
                    "target": target, "message": message})
    return out


def build():
    if OUT.exists():
        # 디더링 결과는 재사용하려고 이미지만 남기고 HTML은 다시 만든다
        for p in OUT.rglob("*.html"):
            p.unlink()
    OUT.mkdir(exist_ok=True)
    shutil.copy(ROOT / "static" / "style.css", OUT / "style.css")
    shutil.copy(ROOT / "static" / "dither.js", OUT / "dither.js")
    shutil.copy(ROOT / "static" / "voids.js", OUT / "voids.js")
    shutil.copy(ROOT / "static" / "nav.js", OUT / "nav.js")

    posts = [parse_post(d) for d in sorted(POSTS.iterdir()) if (d / "index.md").exists()]
    posts = [p for p in posts if not p["draft"]]
    posts.sort(key=lambda p: p["date"], reverse=True)

    # 글 페이지 (글 끝에 이전 글 / 목록 / 다음 글)
    for i, p in enumerate(posts):
        older = posts[i + 1] if i + 1 < len(posts) else None
        newer = posts[i - 1] if i > 0 else None
        out_dir = OUT / "p" / p["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        sizes = {}
        ko = render_body(p["body_ko"], p, out_dir, sizes)
        en = render_body(p["body_en"], p, out_dir, sizes) if p["body_en"] else ""
        if en:
            # 영어 원문을 그대로 쓴 글(한국어 쪽과 같음)에는 번역 표시를 붙이지 않음
            ai = ('' if p["body_en"].strip() == p["body_ko"].strip()
                  else '<p class="note ai">Translated with AI assistance.</p>')
            bodies = (f'<div class="body ko">{ko}</div><div class="body en" lang="en">{en}'
                      f'{ai}</div>')
        elif all(l.strip().startswith("![") for l in p["body_ko"].splitlines() if l.strip()):
            # 사진만 있는 글은 언어와 상관없으므로 안내 문구 없이 그대로
            bodies = f'<div class="body">{ko}</div>'
        else:
            bodies = (
                '<p class="en note" lang="en">This post is in Korean only. '
                'English translation in preparation.</p>'
                f'<div class="body">{ko}</div>'
            )
        tags = " ".join(f"<span>{html.escape(t)}</span>" for t in p["tags"])
        body = tpl("post.html").substitute(
            heading=(f'<h1>{bi(html.escape(p["title"]), html.escape(p["title_en"]))}</h1>'
                     if p["title"] else ""),
            date=p["date"].replace("-", "."),
            tags=tags,
            bodies=bodies,
            pager=pager(older, newer),
        )
        f = out_dir / "index.html"
        f.write_text(base(label(p), body, "../../"), encoding="utf-8")
        page_weight_fill(f, list(sizes))

    # 첫 페이지
    body = tpl("index.html").substitute(
        desc=bi(SITE_DESC, SITE_DESC_EN), list=post_list_by_year(posts, "")
    )
    f = OUT / "index.html"
    f.write_text(base(SITE_TITLE, body, ""), encoding="utf-8")
    page_weight_fill(f, [])

    # NFC 스티커 입구: /n/<code>/
    by_slug = {p["slug"]: p for p in posts}
    for s in read_stickers():
        d = OUT / "n" / s["code"]
        d.mkdir(parents=True, exist_ok=True)
        target = by_slug.get(s["target"])
        words = []
        if s["target"].startswith("단어:"):
            words = [w.strip() for w in s["target"][3:].split(",") if w.strip()]
        if words:
            # 단어가 어절 첫머리에 올 때만 (예: '일종이다'의 '종이'는 제외)
            pat = re.compile("|".join(f"(?<![가-힣]){re.escape(w)}" for w in words))
            hits = [p for p in posts if pat.search(p["body_ko"] + " " + p["title"])]
            lead = (
                f'<p class="next">{bi("이어지는 글", "Continue")} · '
                f'{html.escape(", ".join(words))}</p>'
                + post_list_html(hits, "../../")
                + f'<p class="sec">{bi("모든 글", "All posts")}</p>'
            )
        elif target:
            t = (bi(html.escape(target["title"]), html.escape(target["title_en"]))
                 if target["title"] else html.escape(target["excerpt"]))
            lead = (
                f'<p class="next">{bi("이어지는 글", "Continue")} → '
                f'<a href="../../p/{target["slug"]}/index.html">{t}</a></p>'
            )
        else:
            lead = ""
        message = (f'<p class="message">{html.escape(s["message"])}</p>'
                   if s["message"] else "")
        body = tpl("sticker.html").substitute(
            message=message,
            work=html.escape(s["work"]),
            work_en=html.escape(s["work_en"] or s["work"]),
            code=html.escape(s["code"]),
            lead=lead,
            list=post_list_by_year(posts, "../../"),
        )
        f = d / "index.html"
        f.write_text(base(s["work"], body, "../../"), encoding="utf-8")
        page_weight_fill(f, [])

    # RSS
    items = "\n".join(
        f"<item><title>{html.escape(label(p))}</title>"
        f"<link>{SITE_URL}/p/{p['slug']}/</link><guid>{SITE_URL}/p/{p['slug']}/</guid>"
        f"<pubDate>{p['date']}</pubDate></item>"
        for p in posts
    )
    (OUT / "rss.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>{SITE_TITLE}</title><link>{SITE_URL}</link>"
        f"<description>{SITE_DESC}</description>{items}</channel></rss>",
        encoding="utf-8",
    )
    print(f"완료: 글 {len(posts)}개, 스티커 입구 {len(read_stickers())}개 → {OUT}")


if __name__ == "__main__":
    build()
