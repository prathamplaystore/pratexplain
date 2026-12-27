#!/usr/bin/env python3
"""Assemble a pratexplain report from small part files.

Usage:  python scripts/assemble.py <report_dir>

<report_dir>/
  meta.json            header + footer facts
  parts/NN-name.html          raw section fragment (map zones, tables). Needs an id="..." on its
                              first <section>; optional first line <!-- nav: Label -->
  parts/NN-name.diagram.md    one diagram: "key: value" lines, then a ```mermaid block

Parts are placed in filename order. Writes pratexplain.html (or pratexplain-light.html when
meta.level == "light") and diagrams.md. Template CSS, colour classDefs, legends, nav,
Mermaid loader and zoom are all added here, so the model never retypes them.
Standard library only.
"""
import html
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TPL_MAP = SKILL / "templates" / "prat-explainer.html"
TPL_ADD = SKILL / "templates" / "diagram-addon.html"

CLASSDEFS = """
  classDef fe fill:#e2e5f4,stroke:#4b5aa8,color:#1c2427
  classDef be fill:#dcefdc,stroke:#2f7d3b,color:#1c2427
  classDef db fill:#f6e6d4,stroke:#b8620b,color:#1c2427
  classDef ext fill:#e6e8e9,stroke:#7a7f82,color:#1c2427
  classDef person fill:#d9ecea,stroke:#136f6a,color:#1c2427
  classDef inferred stroke-dasharray:5 4
  classDef new stroke:#6b4fa0,stroke-width:3px
  classDef changed stroke:#8a6a00,stroke-width:3px
  classDef planned fill:#ebe4f5,stroke:#6b4fa0,stroke-dasharray:6 4,color:#6b4fa0"""

LEGEND = {
    "person":   ("People",   "background:#d9ecea;border-color:#136f6a"),
    "fe":       ("Frontend", "background:#e2e5f4;border-color:#4b5aa8"),
    "be":       ("Backend",  "background:#dcefdc;border-color:#2f7d3b"),
    "db":       ("Data",     "background:#f6e6d4;border-color:#b8620b"),
    "ext":      ("External", "background:#e6e8e9;border-color:#7a7f82"),
    "inferred": ("Inferred (not confirmed in code)", "border-color:#7a7f82;border-style:dashed"),
    "planned":  ("Planned (from PRD, not built)", "background:#ebe4f5;border-color:#6b4fa0;border-style:dashed"),
    "new":      ("New (Plan mode)", "border-color:#6b4fa0;border-width:3px"),
    "changed":  ("Changed since last run", "border-color:#8a6a00;border-width:3px"),
}
BOX = {
    "217,236,234": "person", "226,229,244": "fe", "220,239,220": "be",
    "246,230,212": "db", "230,232,233": "ext", "235,228,245": "planned",
}

LIGHT_WARNING = (
    "Light scan: may be inaccurate, verify before acting. No line by line code read, "
    "READMEs may be stale, runtime wiring (DI / plugins / hooks) easy to miss, ERD can be "
    "partial, status mostly inferred, sequences reconstructed from route names, not traced."
)

EXTRA_CSS = """
.diagram .canvas { min-height: 320px; position: relative; overflow: hidden; }
.diagram .canvas .mermaid { justify-content: safe center; }
.diagram .canvas svg { max-width: 100% !important; height: auto; }
.diagram .canvas::after { content: "Click to zoom"; position: absolute; right: 10px; top: 8px; font-family: var(--mono); font-size: 0.68rem; color: var(--muted); background: var(--panel); padding: 1px 6px; border: 1px solid var(--line); border-radius: 4px; }
dialog.zoom .body { overflow: auto; }
dialog.zoom svg { width: auto !important; max-width: none !important; min-width: 0 !important; height: auto; }
.diagram .colors { margin-bottom: -4px; }
.warnbar { border: 1.5px dashed var(--warn); background: var(--warn-soft); color: var(--warn); border-radius: 8px; padding: 8px 12px; font-size: 0.86rem; }
"""

SAFE_TAG_RE = re.compile(r"&lt;(/?(?:code|b|strong|em|i|small|br)\s*/?)&gt;", re.I)
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")


def safe_inline(text: str) -> str:
    """Escape HTML while preserving basic inline formatting tags and converting `code` spans."""
    escaped = html.escape(text, quote=False)
    escaped = SAFE_TAG_RE.sub(r"<\1>", escaped)
    return INLINE_CODE_RE.sub(r"<code>\1</code>", escaped)


def style_block(path: Path) -> str:
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8-sig"), flags=re.S)
    m = re.search(r"<style[^>]*>\s*(.*?)</style>", text, re.S | re.I)
    return m.group(1) if m else ""


def parse_diagram(text: str, name: str):
    m = re.search(r"```mermaid\s*\n(.*?)```", text, re.S)
    if not m:
        sys.exit(f"{name}: no ```mermaid block")
    fields, asks = {}, []
    for line in text[: m.start()].splitlines():
        if ":" not in line or not line.strip():
            continue
        k, v = line.split(":", 1)
        k, v = k.strip().lower(), v.strip()
        if k == "ask":
            asks.append(v)
        else:
            fields[k] = v
    for req in ("id", "title"):
        if req not in fields:
            sys.exit(f"{name}: missing '{req}:' line")
    return fields, asks, m.group(1).rstrip()


def detect_kind(src: str) -> str:
    """Detect Mermaid diagram type, ignoring leading blank lines, comments, and YAML frontmatter."""
    lines = src.splitlines()
    i = 0
    if i < len(lines) and lines[i].strip() == "---":
        i += 1
        while i < len(lines) and lines[i].strip() != "---":
            i += 1
        i += 1
    while i < len(lines):
        s = lines[i].strip()
        if not s or s.startswith("%%"):
            i += 1
            continue
        return s.split(None, 1)[0]
    return ""


def er_entities(src: str) -> set[str]:
    names = set(re.findall(r"^\s*([A-Za-z_][\w-]*)\s*(?:[|}o][|o{]\s*(?:--|\.\.)|\{)", src, re.M))
    names |= set(re.findall(r"(?:--|\.\.)\s*[|{o}][|o{}]\s*([A-Za-z_][\w-]*)", src))
    return names


# Multi-char openers ordered longest first so [( matches before [
NODE_SHAPES = [
    ("[(", ")]"), ("([", "])"), ("[[", "]]"), ("((", "))"),
    ("[/", "/]"), ("[\\", "\\]"), ("{", "}"), ("[", "]"), ("(", ")"),
]
INNER_PAIRS = {"(": ")", "[": "]", "{": "}"}
ID_CHAR_RE = re.compile(r"[A-Za-z0-9_-]")
ARROW_EDGE_PIPE_RE = re.compile(r"(-->|---|-\.->|-\.-|==>|<-->|o--o|x--x|-->|==>)(\|)([^|\n]+)(\|)")


def _find_matching_node_end(line: str, start: int, opener: str, closer: str) -> int:
    """Find index where `closer` starts for a node opened at `start` (right after `opener`)."""
    n = len(line)
    i = start
    in_quote = False
    depth_stack: list[str] = []
    # Single-char opener uses bracket depth for same-type nested brackets
    while i < n:
        ch = line[i]
        if ch == '"':
            in_quote = not in_quote
            i += 1
            continue
        if in_quote:
            i += 1
            continue
        # Only match outer closer when all nested inner brackets are closed
        if not depth_stack and line.startswith(closer, i):
            # Ensure next char is a valid Mermaid token boundary after a node
            after = i + len(closer)
            if after == n or line[after] in " \t:;-=&":
                return i
        if ch in INNER_PAIRS:
            depth_stack.append(INNER_PAIRS[ch])
        elif depth_stack and ch == depth_stack[-1]:
            depth_stack.pop()
        elif not depth_stack and line.startswith(closer, i):
            return i
        i += 1
    return -1


def _quote_flowchart_line(line: str) -> tuple[str, int]:
    """Quote unquoted node labels and edge |...| labels that contain brackets."""
    fixed = 0
    # 1. Quote unquoted edge labels like -->|calls (HTTP)|
    def fix_pipe(m):
        nonlocal fixed
        lab = m.group(3)
        if (lab.startswith('"') and lab.endswith('"')) or not re.search(r"[()\[\]{}]", lab):
            return m.group(0)
        fixed += 1
        return f'{m.group(1)}|"{lab.replace(chr(34), "#quot;")}"|'

    line = ARROW_EDGE_PIPE_RE.sub(fix_pipe, line)

    # 2. Scan node definitions with balanced bracket matching
    out: list[str] = []
    n = len(line)
    i = 0
    in_quote = False
    while i < n:
        ch = line[i]
        if ch == '"':
            in_quote = not in_quote
            out.append(ch)
            i += 1
            continue
        if in_quote:
            out.append(ch)
            i += 1
            continue
        # Look for an identifier followed by optional whitespace + shape opener
        if re.match(r"[A-Za-z_]", ch) and (i == 0 or not ID_CHAR_RE.match(line[i - 1])):
            j = i + 1
            while j < n and ID_CHAR_RE.match(line[j]):
                j += 1
            ident = line[i:j]
            k = j
            while k < n and line[k] == " ":
                k += 1
            # Skip Mermaid keywords that aren't node ids
            if ident in ("flowchart", "graph", "subgraph", "end", "direction", "style", "class", "classDef", "linkStyle", "click"):
                out.append(ident)
                i = j
                continue
            matched_shape = None
            for opener, closer in NODE_SHAPES:
                if line.startswith(opener, k):
                    matched_shape = (opener, closer)
                    break
            if matched_shape and (k == j or line[:i].lstrip().startswith("subgraph ")):
                opener, closer = matched_shape
                lab_start = k + len(opener)
                lab_end = _find_matching_node_end(line, lab_start, opener, closer)
                if lab_end != -1:
                    lab = line[lab_start:lab_end]
                    already_quoted = len(lab) >= 2 and lab.startswith('"') and lab.endswith('"')
                    if not already_quoted and re.search(r"[()\[\]{}|]", lab):
                        safe_lab = lab.replace('"', "#quot;")
                        out.append(f'{ident}{line[j:k]}{opener}"{safe_lab}"{closer}')
                        fixed += 1
                    else:
                        out.append(line[i : lab_end + len(closer)])
                    i = lab_end + len(closer)
                    continue
            out.append(ident)
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out), fixed


def quote_labels(src: str):
    """Quote flowchart node/edge labels containing brackets: the #1 cause of 'Syntax error in text'."""
    out, fixed = [], 0
    for line in src.splitlines():
        if re.match(r"\s*(classDef|class|style|linkStyle|click|%%)\b", line):
            out.append(line)
            continue
        new_line, n = _quote_flowchart_line(line)
        fixed += n
        out.append(new_line)
    return "\n".join(out), fixed


ENTITY_RE = re.compile(r"(&#?\w+;|#\w+;)")
SEQ_BLOCK_RE = re.compile(r"^(\s*(?:alt|else|opt|loop|par|and|critical|option|break|Note\b[^:]*))(\s+|:)(.*)$")


def _escape_seq_semicolons(text: str) -> tuple[str, int]:
    """Escape raw ';' to '#59;' without mangling existing entities like #quot; or &amp;."""
    tokens: list[str] = []
    masked = ENTITY_RE.sub(lambda m: tokens.append(m.group(0)) or f"\x00{len(tokens)-1}\x00", text)
    count = masked.count(";")
    if count:
        masked = masked.replace(";", "#59;")
    restored = re.sub(r"\x00(\d+)\x00", lambda m: tokens[int(m.group(1))], masked)
    return restored, count


def prepare(src: str):
    """Add classDefs / default styling; return (mermaid, legend keys in use)."""
    kind = detect_kind(src)
    used: set[str] = set()
    if kind in ("flowchart", "graph"):
        src, n = quote_labels(src)
        if n:
            print(f"  auto-quoted {n} label(s) containing brackets")
        used |= set(re.findall(r":::(\w+)", src))
        for m in re.finditer(r"^\s*class\s+[\w,]+\s+([\w,]+)\s*$", src, re.M):
            used |= set(m.group(1).split(","))
        src = re.sub(r"^\s*classDef .*$\n?", "", src, flags=re.M).rstrip() + CLASSDEFS
    elif kind == "erDiagram":
        styled = set(re.findall(r"^\s*([A-Za-z_][\w-]*):::(\w+)", src, re.M))
        has = {n for n, _ in styled}
        used |= {c for _, c in styled}
        add = []
        for n in sorted(er_entities(src) - has):
            c = "planned" if n.upper().endswith("_PLANNED") else "db"
            add.append(f"  {n}:::{c}")
            used.add(c)
        src = re.sub(r"^\s*classDef .*$\n?", "", src, flags=re.M).rstrip()
        src += (
            ("\n" + "\n".join(add) if add else "")
            + "\n  classDef db fill:#f6e6d4,stroke:#b8620b,color:#1c2427"
            + "\n  classDef planned fill:#ebe4f5,stroke:#6b4fa0,stroke-dasharray:6 4,color:#6b4fa0"
        )
    elif kind == "sequenceDiagram":
        # ';' ends a statement in sequence diagrams: escape inside messages, notes, and alt/loop headers
        fixed_semi = 0
        seq_lines = []
        for ln in src.splitlines():
            stripped = ln.strip()
            if stripped.startswith(("box", "rect", "%%")):
                seq_lines.append(ln)
                continue
            if ":" in ln:
                head, tail = ln.split(":", 1)
                tail, c = _escape_seq_semicolons(tail)
                fixed_semi += c
                seq_lines.append(f"{head}:{tail}")
            else:
                bm = SEQ_BLOCK_RE.match(ln)
                if bm and ";" in bm.group(3):
                    tail, c = _escape_seq_semicolons(bm.group(3))
                    fixed_semi += c
                    seq_lines.append(f"{bm.group(1)}{bm.group(2)}{tail}")
                else:
                    seq_lines.append(ln)
        if fixed_semi:
            print(f"  auto-escaped {fixed_semi} semicolon(s) in sequence text")
        src = "\n".join(seq_lines)
        for rgb in re.findall(r"(?:box|rect)\s+rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", src):
            k = BOX.get(",".join(rgb))
            if k:
                used.add(k)
    elif kind.startswith("stateDiagram") or kind == "classDiagram":
        used |= set(re.findall(r":::(\w+)", src))
    order = list(LEGEND)
    return src, [k for k in order if k in used]


def legend_html(keys: list[str]) -> str:
    if not keys:
        return ""
    items = "".join(f'<span><span class="sw" style="{LEGEND[k][1]}"></span>{LEGEND[k][0]}</span>' for k in keys)
    return f'<div class="colors" aria-label="Colour key">{items}</div>'


def diagram_section(fields: dict, asks: list[str], src: str):
    src, keys = prepare(src)
    # Escape HTML in <pre> so repo text cannot break out of <pre> or inject scripts;
    # the browser decodes entities back into textContent for Mermaid (preserving <br/> & <small>).
    pre_src = html.escape(src, quote=False)
    ask = "".join(f"<li>“{safe_inline(a)}”</li>" for a in asks)
    explain = ""
    if fields.get("what") or fields.get("why") or asks:
        explain = (
            '<div class="explain">'
            f'<div><h3>What this shows</h3><p>{safe_inline(fields.get("what", ""))}</p></div>'
            f'<div><h3>Why it matters</h3><p>{safe_inline(fields.get("why", ""))}</p></div>'
            f'<div class="ask"><h3>Questions to ask AI coder</h3><ul>{ask}</ul></div></div>'
        )
    sources = f'<p class="sources">Sources: {safe_inline(fields["sources"])}</p>' if fields.get("sources") else ""
    sec = (
        f'<section class="zone diagram" id="{html.escape(fields["id"])}" aria-label="{html.escape(fields["title"])}">\n'
        f'  <header><h2>{safe_inline(fields["title"])}</h2><span class="as">{safe_inline(fields.get("kind", ""))}</span></header>\n'
        f'  {legend_html(keys)}\n'
        f'  <div class="canvas"><pre class="mermaid">\n{pre_src}\n  </pre></div>\n'
        f'  {explain}\n  {sources}\n</section>\n'
    )
    return sec, src


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = Path(sys.argv[1]).resolve()
    meta_path = root / "meta.json"
    if not meta_path.is_file():
        sys.exit(f"missing {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    parts_dir = root / "parts"
    parts = sorted(p for p in parts_dir.glob("*") if p.is_file()) if parts_dir.is_dir() else []
    if not parts:
        sys.exit("no parts/ files")
    light = meta.get("level", "deep").lower() == "light"

    body, nav, md, ids = [], [], [], set()
    for p in parts:
        if p.name.endswith(".diagram.md"):
            fields, asks, src = parse_diagram(p.read_text(encoding="utf-8-sig"), p.name)
            sec, final = diagram_section(fields, asks, src)
            sid, label = fields["id"], fields.get("nav") or fields["title"]
            md.append(f'## {fields["title"]}  <!-- id: {sid} -->\n\n```mermaid\n{final}\n```\n')
        elif p.suffix == ".html":
            sec = p.read_text(encoding="utf-8-sig")
            m = re.search(r'id="([^"]+)"', sec)
            n = re.search(r"<!--\s*nav:\s*(.*?)\s*-->", sec)
            sid = m.group(1) if m else None
            label = n.group(1) if n else None
        else:
            continue
        if sid:
            if sid in ids:
                sys.exit(f"duplicate section id '{sid}' in {p.name}")
            ids.add(sid)
            if label:
                nav.append(f'<a href="#{html.escape(sid)}">{html.escape(label)}</a>')
        body.append(sec)

    joined = "\n".join(body)
    status = ""
    if 'class="chip c-' in joined:
        status = (
            '<div class="legend"><span><span class="chip c-live">live</span> running and verified</span>'
            '<span><span class="chip c-part">partly</span> running, not fully verified</span>'
            '<span><span class="chip c-off">off</span> switched off on purpose</span>'
            '<span><span class="chip c-plan">coming</span> planned, not built</span></div>'
        )
    warn = meta.get("warning") or (LIGHT_WARNING if light else "")
    warn_html = f'<div class="warnbar">⚠️ {safe_inline(warn)}</div>' if warn else ""
    sub = " · ".join(
        x for x in [
            ("Light scan" if light else "Deep scan"),
            meta.get("mode"),
            meta.get("scope"),
            f'as of {meta["as_of"]}' if meta.get("as_of") else None,
        ] if x
    )
    title = meta.get("title", "Architecture")
    would = f'<p>Deep mode would add: {safe_inline(meta["deep_would_add"])}</p>' if light and meta.get("deep_would_add") else ""

    add_text = TPL_ADD.read_text(encoding="utf-8-sig")
    tail = add_text[add_text.index('<dialog class="zoom" id="zoom"'):]
    css = style_block(TPL_MAP) + style_block(TPL_ADD) + EXTRA_CSS

    out = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}{' (Light scan)' if light else ''}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;800&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>{css}</style></head>
<body><div class="wrap">
<header style="display:grid;gap:8px">
  <h1>{safe_inline(title)}</h1>
  <p class="mono" style="color:var(--muted)">{html.escape(sub)}</p>
  {f'<p class="lede">{safe_inline(meta["lede"])}</p>' if meta.get("lede") else ''}
  {warn_html}
  {status}
</header>
<nav class="toc" aria-label="Sections">{''.join(nav)}</nav>
{joined}
<footer>{safe_inline(meta.get("provenance", ""))}{would}</footer>
</div>
{tail}
</body>
</html>
"""
    name = "pratexplain-light.html" if light else "pratexplain.html"
    (root / name).write_text(out, encoding="utf-8")
    (root / "diagrams.md").write_text(f"# {title}: diagrams\n\n" + "\n".join(md), encoding="utf-8")
    print(f"wrote {root / name} ({len(out)//1024} KB, {len(body)} sections, {len(md)} diagrams) and diagrams.md")


if __name__ == "__main__":
    main()
