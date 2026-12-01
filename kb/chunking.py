"""Part 2a — Chunking.

Two strategies so you can *measure* the difference in the benchmark:

  fixed    - sliding window of N characters (the naive baseline, provided)
  heading  - one chunk per markdown section, prefixed with a breadcrumb
             "Page title > H2 > H3" so a chunk still makes sense out of context (you write it)

Every chunk is a dict:
    {"id": "graph-nexus-features-pdf-export#3", "slug": ..., "title": ..., "section": ...,
     "breadcrumb": "PDF Export > Dependencies", "text": "PDF Export > Dependencies\n\nNone. ..."}
"""
from __future__ import annotations

import re

from .crawl import load_pages

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_FENCE = re.compile(r"^```")


def fixed_chunks(page: dict, size: int = 1200, overlap: int = 200) -> list[dict]:
    """Naive baseline: cut the page body every `size` characters with `overlap`."""
    body = page["markdown"]
    out, start, i = [], 0, 0
    while start < len(body):
        text = body[start:start + size]
        out.append(_chunk(page, i, page["title"], text))
        i += 1
        start += size - overlap
    return out


def _blocks(body: str) -> list[str]:
    """Tách thân thành các khối theo dòng trống, nhưng KHÔNG tách bên trong code fence."""
    blocks: list[str] = []
    cur: list[str] = []
    in_code = False
    for line in body.splitlines():
        if _FENCE.match(line):
            in_code = not in_code
        if not in_code and not line.strip():     # dòng trống ngoài code -> hết khối
            if cur:
                blocks.append("\n".join(cur))
                cur = []
            continue
        cur.append(line)
    if cur:
        blocks.append("\n".join(cur))
    return blocks


def _split_long_block(block: str, max_chars: int) -> list[str]:
    """Chia một block > max_chars theo dòng; dòng quá dài thì cắt theo ký tự."""
    lines = block.splitlines()
    fence_open = lines[0] if lines and _FENCE.match(lines[0]) else None
    if fence_open:                                   # bỏ fence mở/đóng, bọc lại từng mảnh sau
        inner = lines[1:]
        if inner and _FENCE.match(inner[-1]):
            inner = inner[:-1]
        lines = inner
        budget = max_chars - len(fence_open) - 5     # chừa chỗ cho "\n" + "\n```"
    else:
        budget = max_chars

    pieces: list[str] = []
    cur = ""
    for line in lines:
        while len(line) > budget:                    # dòng đơn lẻ quá dài: cắt theo ký tự
            if cur:
                pieces.append(cur)
                cur = ""
            pieces.append(line[:budget])
            line = line[budget:]
        if cur and len(cur) + 1 + len(line) > budget:
            pieces.append(cur)
            cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur:
        pieces.append(cur)

    if fence_open:
        pieces = [f"{fence_open}\n{p}\n```" for p in pieces]
    return pieces


def _split_body(body: str, max_chars: int) -> list[str]:
    """Gom block thành mảnh <= max_chars; block đơn lẻ quá dài được chia tiếp."""
    if len(body) <= max_chars:
        return [body]
    pieces: list[str] = []
    cur = ""
    for block in _blocks(body):
        if len(block) > max_chars:                   # block quá dài: flush rồi chia riêng
            if cur:
                pieces.append(cur)
                cur = ""
            pieces.extend(_split_long_block(block, max_chars))
        elif cur and len(cur) + 2 + len(block) > max_chars:
            pieces.append(cur)
            cur = block
        else:
            cur = f"{cur}\n\n{block}" if cur else block
    if cur:
        pieces.append(cur)
    return pieces


def heading_chunks(page: dict, max_chars: int = 2000) -> list[dict]:
    """One chunk per section, text prefixed with its breadcrumb. (docstring giữ như file gốc)"""
    chunks: list[dict] = []
    path: list[tuple[int, str]] = []      # stack (level, text); H1 không được push
    buf: list[str] = []
    in_code = False
    counter = 0

    def breadcrumb() -> str:
        return " > ".join([page["title"]] + [t for _, t in path])

    def flush() -> None:
        nonlocal counter
        body = "\n".join(buf).strip()
        buf.clear()
        if not body:                      # section rỗng thì bỏ qua
            return
        bc = breadcrumb()
        for piece in _split_body(body, max_chars):
            chunks.append(_chunk(page, counter, bc, f"{bc}\n\n{piece.strip()}"))
            counter += 1

    for line in page["markdown"].splitlines():
        if _FENCE.match(line):
            in_code = not in_code
            buf.append(line)              # dòng fence thuộc thân section
            continue
        m = None if in_code else _HEADING.match(line)
        if m:
            level, text = len(m.group(1)), m.group(2).strip()
            flush()                                      # 1. flush bằng path cũ
            while path and path[-1][0] >= level:         # 2. bỏ mục level >= n
                path.pop()
            if level >= 2:                               # 3. H1 là tiêu đề trang
                path.append((level, text))
            continue                                     # heading không vào thân
        buf.append(line)

    flush()                                              # flush section cuối trang
    return chunks


def _chunk(page: dict, i: int, breadcrumb: str, text: str) -> dict:
    return {"id": f"{page['slug']}#{i}", "slug": page["slug"], "title": page["title"],
            "section": page.get("section", ""), "breadcrumb": breadcrumb, "text": text}


def build_chunks(strategy: str = "heading", pages: list[dict] | None = None) -> list[dict]:
    pages = pages if pages is not None else load_pages()
    fn = heading_chunks if strategy == "heading" else fixed_chunks
    return [c for p in pages for c in fn(p)]


if __name__ == "__main__":
    for strategy in ("fixed", "heading"):
        chunks = build_chunks(strategy)
        sizes = sorted(len(c["text"]) for c in chunks)
        print(f"{strategy:8s} {len(chunks):5d} chunks, median {sizes[len(sizes) // 2]} chars, max {sizes[-1]}")
    sample = [c for c in build_chunks("heading") if c["slug"].endswith("pdf-export")][:3]
    for c in sample:
        print("\n---", c["id"], "|", c["breadcrumb"], "\n", c["text"][:300])
