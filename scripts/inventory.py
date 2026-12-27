#!/usr/bin/env python3
"""Write a compact repository inventory for pratexplain (Light and Deep scans).

Usage:
    python scripts/inventory.py <repo_dir> [output_file]

Collects deterministic facts once so models do not re-list or open every file:
- repo summary (LOC by language, git ref/date, detected layers)
- folder tree (up to 3 levels, skipping dependency/build/cache dirs)
- docs & planning files (README, PRD/spec/roadmap/TODO, top headings)
- manifests, declared scripts/entry points, and dependencies
- entry points, HTTP routes, CLI commands, hooks/schedulers
- schema / migrations / ORM models (table & model summaries)
- config & env key names (NEVER values)
- CI / deploy / infra files and test counts

Standard library only. Cross-platform (UTF-8).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env", ".env",
    "dist", "build", "out", "target", ".next", ".nuxt", ".svelte-kit",
    "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", ".tox",
    "coverage", ".coverage", ".idea", ".vscode", ".turbo", ".cache",
    "vendor", "Pods", "DerivedData",
}
SKIP_DIR_SUFFIXES = (".egg-info", ".dist-info")

CODE_EXTS = {
    ".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript",
    ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".rb": "Ruby",
    ".php": "PHP", ".cs": "C#", ".swift": "Swift", ".dart": "Dart",
    ".sql": "SQL", ".sh": "Shell", ".ps1": "PowerShell", ".vue": "Vue", ".svelte": "Svelte",
}
FE_EXTS = {".tsx", ".jsx", ".vue", ".svelte"}
BE_LANG_EXTS = {".py", ".go", ".rs", ".java", ".kt", ".rb", ".php", ".cs"}
FE_DEPS = {"react", "next", "vue", "nuxt", "svelte", "angular", "@angular/core", "vite", "astro", "solid-js"}
BE_DEPS = {"fastapi", "flask", "django", "starlette", "express", "fastify", "koa", "hono", "nestjs", "@nestjs/core", "gin", "echo", "actix-web", "axum", "rails"}
DATA_DEPS = {"sqlalchemy", "prisma", "@prisma/client", "drizzle-orm", "typeorm", "sequelize", "mongoose", "psycopg", "psycopg2", "asyncpg", "pymongo", "redis", "sqlite3", "alembic"}

MANIFEST_NAMES = {
    "package.json", "pyproject.toml", "requirements.txt", "requirements-dev.txt",
    "go.mod", "Cargo.toml", "Gemfile", "composer.json", "pubspec.yaml",
    "pom.xml", "build.gradle", "build.gradle.kts",
}
ENTRY_RE = re.compile(
    r"(^|/)(main|app|index|server|cli|__main__|wsgi|asgi|manage|routes?|router|handlers?|controllers?|endpoints?|views?|api|urls)\.[^/]+$",
    re.I,
)
BE_ENTRY_RE = re.compile(
    r"(^|/)(server|cli|__main__|wsgi|asgi|manage|routes?|router|handlers?|controllers?|endpoints?|api|urls|worker|jobs?)\.[^/]+$|(^|/)pages/api/|(^|/)app/api/.+/route\.[^/]+$",
    re.I,
)
SCHEMA_RE = re.compile(
    r"(^|/)([^/]*(schema|migration|models?|database|repository|entities|tables|\bdb\b|\bstore\b)[^/]*\.(py|ts|tsx|js|jsx|go|rs|rb|java|kt|cs|php|dart|sql|prisma|graphql|proto)|[^/]+\.sql|schema\.prisma)$",
    re.I,
)
PLAN_DOC_RE = re.compile(
    r"(^|/)[^/]*(readme|claude|agents|contributing|changes|changelog|todo|roadmap|prd|spec|plan|architecture|design)[^/]*\.md$",
    re.I,
)
TEST_RE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(\.|_)(test|spec)\.[^/]+$|^test_[^/]+\.py$", re.I)
CI_DEPLOY_RE = re.compile(
    r"(^\.github/workflows/|^\.gitlab-ci\.yml$|(^|/)dockerfile(\.[^/]+)?$|(^|/)docker-compose[^/]*\.ya?ml$|"
    r"(^|/)(makefile|procfile|vercel\.json|fly\.toml|netlify\.toml|render\.yaml|railway\.json)$|"
    r"\.tf$|(^|/)k8s/|(^|/)\.claude/)",
    re.I,
)

ROUTE_PATTERNS = [
    re.compile(r"""@(?:app|router|bp|api)\.(?:get|post|put|patch|delete|route|websocket)\s*\([^)]+\)"""),
    re.compile(r"""\b(?:app|router|server)\.(?:get|post|put|patch|delete|use)\s*\(\s*['"`][^'"`]+['"`]"""),
    re.compile(r"""\bhttp\.Handle(?:Func)?\s*\(\s*['"`][^'"`]+['"`]"""),
    re.compile(r"""\b(?:re_)?path\s*\(\s*['"][^'"]+['"]"""),
    re.compile(r"""@(?:Get|Post|Put|Patch|Delete|RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping)\s*\([^)]*\)"""),
    re.compile(r"""\badd_parser\s*\(\s*['"`][^'"`]+['"`]"""),
    re.compile(r"""@(?:click|cli|app)\.command\s*\([^)]*\)"""),
]
NEXT_ROUTE_RE = re.compile(r"(^|/)(?:src/)?(?:app|pages)/(?:api/)?.+/(?:route|page)\.(?:tsx?|jsx?)$")
ENV_REF_RE = re.compile(
    r"""(?:os\.environ(?:\.get)?\s*[\[(]\s*['"]|os\.getenv\s*\(\s*['"]|process\.env\.|import\.meta\.env\.|env\(['"])([A-Z][A-Z0-9_]{2,})"""
)
ENV_KEY_RE = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
SQL_CREATE_HEAD_RE = re.compile(
    r"""CREATE\s+(?:TEMP(?:ORARY)?\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?((?:[`"'\[]?\w+[`"'\]]?\.)?[`"'\[]?\w+[`"'\]]?)\s*\(""",
    re.I,
)
ORM_CLASS_RE = re.compile(r"^\s*class\s+([A-Z]\w+)\s*\(([^)]*(?:Base|Model|SQLModel|Document|Table)[^)]*)\):", re.M)
DRIZZLE_TABLE_RE = re.compile(r"""\b(?:pgTable|sqliteTable|mysqlTable)\s*\(\s*['"`]([^'"`]+)['"`]""")
PRISMA_MODEL_RE = re.compile(r"^\s*model\s+(\w+)\s*\{([^}]+)\}", re.M)
TEST_FN_RE = re.compile(r"^\s*(?:async\s+)?def\s+test_\w+|\b(?:it|test)\s*\(\s*['\"`]", re.M)


def read_safe(path: Path, max_bytes: int = 120_000) -> str:
    try:
        with path.open("rb") as f:
            raw = f.read(max_bytes)
        if b"\x00" in raw[:2048]:
            return ""
        return raw.decode("utf-8-sig", errors="replace")
    except OSError:
        return ""


def cap_list(items: list[str], limit: int, label: str = "more") -> list[str]:
    if len(items) <= limit:
        return items
    return items[:limit] + [f"- … ({len(items) - limit} {label} omitted)"]


def cap_inline(items: list[str], limit: int) -> str:
    if len(items) <= limit:
        return ", ".join(items)
    return ", ".join(items[:limit]) + f" … (+{len(items) - limit} more)"


def git_info(repo: Path) -> str:
    try:
        branch = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"],
            stderr=subprocess.DEVNULL, text=True, timeout=5,
        ).strip()
        sha = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL, text=True, timeout=5,
        ).strip()
        return f"{branch} @ {sha}"
    except Exception:
        return "no git metadata"


def walk_repo(repo: Path) -> list[Path]:
    if (repo / ".git").exists():
        try:
            raw = subprocess.check_output(
                ["git", "-C", str(repo), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                stderr=subprocess.DEVNULL, timeout=10,
            )
            files: list[Path] = []
            for entry in raw.decode("utf-8", errors="replace").split("\0"):
                if not entry:
                    continue
                p = repo / entry
                rel_parts = Path(entry).parts
                if any(d in SKIP_DIRS or d.endswith(SKIP_DIR_SUFFIXES) for d in rel_parts[:-1]):
                    continue
                if len(rel_parts) >= 2 and rel_parts[0] == "docs" and rel_parts[1] == "architecture":
                    continue
                if p.is_file():
                    files.append(p)
            if files:
                return sorted(files)
        except Exception:
            pass

    files = []
    for root, dirs, filenames in os.walk(repo):
        rel_root = Path(root).relative_to(repo)
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS
            and not d.endswith(SKIP_DIR_SUFFIXES)
            and not (rel_root == Path("docs") and d == "architecture")
        )
        for fn in sorted(filenames):
            files.append(Path(root) / fn)
    return files


def build_tree(repo: Path, files: list[Path], line_counts: dict[str, int], max_depth: int = 3, max_lines: int = 90) -> list[str]:
    shown: list[str] = []
    seen_dirs: set[tuple[str, ...]] = set()
    omitted_in_dir: Counter[tuple[str, ...]] = Counter()
    for f in files:
        rel = f.relative_to(repo)
        parts = rel.parts
        if len(parts) > max_depth:
            omitted_in_dir[parts[:max_depth]] += 1
            for d_len in range(1, max_depth + 1):
                dp = parts[:d_len]
                if dp not in seen_dirs:
                    seen_dirs.add(dp)
                    shown.append("  " * (d_len - 1) + dp[-1] + "/")
            continue
        for d_len in range(1, len(parts)):
            dp = parts[:d_len]
            if dp not in seen_dirs:
                seen_dirs.add(dp)
                shown.append("  " * (d_len - 1) + dp[-1] + "/")
        rel_s = rel.as_posix()
        loc = line_counts.get(rel_s)
        suffix = f" ({loc}L)" if loc is not None else ""
        shown.append("  " * (len(parts) - 1) + parts[-1] + suffix)
    if omitted_in_dir:
        omitted_items = sorted(omitted_in_dir.items())
        for dp, cnt in omitted_items[:15]:
            shown.append(f"  … {'/'.join(dp)}/ has {cnt} deeper file(s)")
        if len(omitted_items) > 15:
            shown.append(f"  … (+{len(omitted_items) - 15} more deep folders omitted)")
    if len(shown) > max_lines:
        extra = len(shown) - max_lines
        shown = shown[:max_lines] + [f"… ({extra} more entries omitted)"]
    return shown


def parse_manifest(rel: str, text: str) -> tuple[list[str], set[str]]:
    lines: list[str] = []
    deps: set[str] = set()
    name = Path(rel).name
    if name == "package.json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return [f"- `{rel}` (invalid JSON)"], deps
        pkg = f"{data.get('name', '?')} {data.get('version', '')}".strip()
        scripts = list((data.get("scripts") or {}).keys())
        d1 = sorted((data.get("dependencies") or {}).keys())
        d2 = sorted((data.get("devDependencies") or {}).keys())
        deps.update(x.lower() for x in d1 + d2)
        lines.append(f"- `{rel}` ({pkg})")
        if scripts:
            lines.append(f"  - scripts: {cap_inline(scripts, 10)}")
        if d1:
            lines.append(f"  - deps ({len(d1)}): {cap_inline(d1, 20)}")
        if d2:
            lines.append(f"  - devDeps ({len(d2)}): {cap_inline(d2, 15)}")
    elif name == "pyproject.toml":
        proj_name = re.search(r'(?m)^name\s*=\s*"([^"]+)"', text)
        ver = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text)
        req_py = re.search(r'(?m)^requires-python\s*=\s*"([^"]+)"', text)
        dep_block = re.search(r"(?ms)^dependencies\s*=\s*\[(.*?)\]", text)
        found_deps = re.findall(r'"([A-Za-z0-9_.-]+)', dep_block.group(1)) if dep_block else []
        scripts_sec = re.search(r"(?ms)^\[project\.scripts\]\s*(.*?)(?:^\[|\Z)", text)
        scripts = re.findall(r'(?m)^([A-Za-z0-9_.-]+)\s*=\s*"([^"]+)"', scripts_sec.group(1)) if scripts_sec else []
        deps.update(x.lower() for x in found_deps)
        hdr = f"{proj_name.group(1) if proj_name else '?'}"
        if ver:
            hdr += f" {ver.group(1)}"
        if req_py:
            hdr += f" (python {req_py.group(1)})"
        lines.append(f"- `{rel}` ({hdr})")
        if scripts:
            lines.append("  - entry scripts: " + cap_inline([f"{k}={v}" for k, v in scripts], 8))
        if found_deps:
            lines.append(f"  - deps: {cap_inline(found_deps, 20)}")
    elif name.startswith("requirements"):
        pkgs = [
            re.split(r"[=<>!~\s;\[]", ln.strip())[0]
            for ln in text.splitlines()
            if ln.strip() and not ln.strip().startswith(("#", "-"))
        ]
        pkgs = [p for p in pkgs if p]
        deps.update(p.lower() for p in pkgs)
        lines.append(f"- `{rel}`: {cap_inline(pkgs, 20)}")
    elif name == "go.mod":
        mod = re.search(r"(?m)^module\s+(\S+)", text)
        go_v = re.search(r"(?m)^go\s+(\S+)", text)
        reqs = re.findall(r"(?m)^\s*([\w./-]+)\s+v[\d.]+", text)
        deps.update(r.lower() for r in reqs)
        lines.append(f"- `{rel}` ({mod.group(1) if mod else '?'}, go {go_v.group(1) if go_v else '?'})")
        if reqs:
            lines.append(f"  - requires ({len(reqs)}): {cap_inline(reqs, 15)}")
    elif name == "Cargo.toml":
        pkg = re.search(r'(?m)^name\s*=\s*"([^"]+)"', text)
        dep_sec = re.search(r"(?ms)^\[dependencies\]\s*(.*?)(?:^\[|\Z)", text)
        crates = re.findall(r"(?m)^([A-Za-z0-9_-]+)\s*=", dep_sec.group(1)) if dep_sec else []
        deps.update(c.lower() for c in crates)
        lines.append(f"- `{rel}` ({pkg.group(1) if pkg else '?'})")
        if crates:
            lines.append(f"  - crates: {cap_inline(crates, 20)}")
    else:
        lines.append(f"- `{rel}`")
    return lines, deps


def _extract_balanced_parens(text: str, open_idx: int) -> str | None:
    """Return content inside balanced (...) starting at `open_idx`, respecting SQL strings/comments."""
    n = len(text)
    depth = 0
    in_quote: str | None = None
    i = open_idx
    while i < n:
        ch = text[i]
        if in_quote:
            if ch == in_quote:
                if i + 1 < n and text[i + 1] == in_quote:
                    i += 2
                    continue
                in_quote = None
            i += 1
            continue
        if ch == "-" and i + 1 < n and text[i + 1] == "-":
            nl = text.find("\n", i)
            i = n if nl == -1 else nl + 1
            continue
        if ch in ("'", '"'):
            in_quote = ch
            i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i]
        i += 1
    return None


def _split_top_level_commas(body: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    in_quote: str | None = None
    i = 0
    n = len(body)
    while i < n:
        ch = body[i]
        if in_quote:
            buf.append(ch)
            if ch == in_quote:
                if i + 1 < n and body[i + 1] == in_quote:
                    buf.append(body[i + 1])
                    i += 2
                    continue
                in_quote = None
            i += 1
            continue
        if ch == "-" and i + 1 < n and body[i + 1] == "-":
            nl = body.find("\n", i)
            i = n if nl == -1 else nl + 1
            buf.append(" ")
            continue
        if ch in ("'", '"'):
            in_quote = ch
            buf.append(ch)
        elif ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def extract_schema_summary(rel: str, text: str) -> list[str]:
    out: list[str] = []
    for m in SQL_CREATE_HEAD_RE.finditer(text):
        tbl = re.sub(r"""[`"'\[\]]""", "", m.group(1))
        body = _extract_balanced_parens(text, m.end() - 1)
        if body is None:
            continue
        cols: list[str] = []
        for item in _split_top_level_commas(body):
            ln = re.sub(r"\s+", " ", item).strip()
            if not ln or re.match(r"^(PRIMARY|FOREIGN|UNIQUE|CHECK|CONSTRAINT|INDEX|KEY)\b", ln, re.I):
                continue
            toks = ln.split()
            if len(toks) >= 2:
                col_name = re.sub(r"""[`"'\[\]]""", "", toks[0])
                cols.append(f"{col_name} {toks[1]}")
        out.append(f"- `{rel}` SQL table `{tbl}`: {cap_inline(cols, 25)}")
    for m in ORM_CLASS_RE.finditer(text):
        out.append(f"- `{rel}` ORM model `{m.group(1)}({m.group(2).strip()})`")
    for m in DRIZZLE_TABLE_RE.finditer(text):
        out.append(f"- `{rel}` Drizzle table `{m.group(1)}`")
    for m in PRISMA_MODEL_RE.finditer(text):
        fields = [ln.strip().split()[0] for ln in m.group(2).splitlines() if ln.strip() and not ln.strip().startswith(("//", "@@"))]
        out.append(f"- `{rel}` Prisma model `{m.group(1)}`: {cap_inline(fields, 25)}")
    return out


def parse_env_example_keys(text: str) -> list[str]:
    """Extract env variable names only from .env.example, ignoring multi-line quoted values."""
    keys: list[str] = []
    in_quote: str | None = None
    for raw in text.splitlines():
        ln = raw.strip()
        if in_quote:
            # Close quote when an unescaped matching quote appears
            if re.search(rf"(?<!\\){re.escape(in_quote)}\s*$", ln):
                in_quote = None
            continue
        if not ln or ln.startswith("#"):
            continue
        m = ENV_KEY_RE.match(ln)
        if not m:
            continue
        keys.append(m.group(1))
        val = m.group(2).strip()
        if val and val[0] in ('"', "'"):
            q = val[0]
            # Multi-line quoted value if opening quote isn't closed on the same line
            if len(val) == 1 or not re.search(rf"(?<!\\){re.escape(q)}\s*(?:#.*)?$", val[1:]):
                in_quote = q
    return keys


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        sys.exit(__doc__)
    repo = Path(sys.argv[1]).resolve()
    if not repo.is_dir():
        sys.exit(f"not a directory: {repo}")

    files = walk_repo(repo)
    lang_loc: Counter[str] = Counter()
    lang_files: Counter[str] = Counter()
    line_counts: dict[str, int] = {}

    manifests: list[str] = []
    all_deps: set[str] = set()
    docs: list[str] = []
    entries: list[str] = []
    be_entry_found = False
    route_hits: list[str] = []
    schema_files: list[str] = []
    schema_summaries: list[str] = []
    env_example_keys: list[str] = []
    env_code_keys: set[str] = set()
    ci_deploy: list[str] = []
    test_files = 0
    test_cases = 0
    be_lang_file_count = 0

    for f in files:
        rel = f.relative_to(repo).as_posix()
        ext = f.suffix.lower()
        name = f.name
        is_test = bool(TEST_RE.search(rel))

        if ext in CODE_EXTS:
            text = read_safe(f)
            loc = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
            line_counts[rel] = loc
            if is_test:
                test_files += 1
                test_cases += len(TEST_FN_RE.findall(text))
            else:
                lang = CODE_EXTS[ext]
                lang_loc[lang] += loc
                lang_files[lang] += 1
                if ext in BE_LANG_EXTS:
                    be_lang_file_count += 1
                if ENTRY_RE.search(rel):
                    entries.append(f"`{rel}` ({loc}L)")
                if BE_ENTRY_RE.search(rel):
                    be_entry_found = True
                if NEXT_ROUTE_RE.search(rel):
                    route_hits.append(f"- `{rel}` (file-based route)")
                for pat in ROUTE_PATTERNS:
                    for m in pat.finditer(text):
                        lno = text.count("\n", 0, m.start()) + 1
                        snippet = re.sub(r"\s+", " ", m.group(0)).strip()
                        route_hits.append(f"- `{rel}:{lno}` {snippet}")
                if SCHEMA_RE.search(rel) or "CREATE TABLE" in text.upper() or "pgTable(" in text or "sqliteTable(" in text:
                    if rel not in schema_files:
                        schema_files.append(rel)
                    schema_summaries.extend(extract_schema_summary(rel, text))
                for m in ENV_REF_RE.finditer(text):
                    env_code_keys.add(m.group(1))
        elif name in MANIFEST_NAMES:
            text = read_safe(f)
            m_lines, m_deps = parse_manifest(rel, text)
            manifests.extend(m_lines)
            all_deps.update(m_deps)
        elif name.lower().startswith(".env.") and any(k in name.lower() for k in ("example", "sample", "template")):
            text = read_safe(f)
            keys = parse_env_example_keys(text)
            if keys:
                env_example_keys.append(f"- `{rel}`: {cap_inline(keys, 25)}")
        elif PLAN_DOC_RE.search(rel) or (rel.startswith("docs/") and ext == ".md"):
            text = read_safe(f, max_bytes=40_000)
            loc = text.count("\n") + 1 if text else 0
            headings = [re.sub(r"^#+\s*", "", ln).strip() for ln in text.splitlines() if re.match(r"^#{1,2}\s+\S", ln)][:6]
            h_str = f" — {', '.join(headings)}" if headings else ""
            docs.append(f"- `{rel}` ({loc}L){h_str}")
        elif SCHEMA_RE.search(rel):
            text = read_safe(f)
            schema_files.append(rel)
            schema_summaries.extend(extract_schema_summary(rel, text))

        if CI_DEPLOY_RE.search(rel):
            ci_deploy.append(f"`{rel}`")

    has_fe = any(Path(r).suffix.lower() in FE_EXTS for r in line_counts) or bool(all_deps & FE_DEPS)
    has_be = bool(all_deps & BE_DEPS) or be_entry_found or be_lang_file_count > 0 or (bool(route_hits) and not has_fe)
    has_data = bool(schema_files) or bool(all_deps & DATA_DEPS)
    has_int = bool(env_example_keys or env_code_keys or ci_deploy)
    layers = [k for k, v in [("FE", has_fe), ("BE/CLI", has_be), ("Data", has_data), ("Integrations/Runtime", has_int)] if v]
    total_src_files = sum(lang_files.values())
    total_src_loc = sum(lang_loc.values())
    lang_summary = ", ".join(f"{lang} ({lang_files[lang]} files, {lang_loc[lang]}L)" for lang, _ in lang_loc.most_common(6)) or "none detected"

    out: list[str] = [
        f"# Inventory: {repo.name}",
        f"- Date: {date.today().isoformat()} · Git: {git_info(repo)}",
        f"- Source: {total_src_files} files, ~{total_src_loc} LOC ({lang_summary})",
        f"- Tests: {test_files} file(s), ~{test_cases} test function(s)",
        f"- Detected layers: {', '.join(layers) or 'none'} (missing: {', '.join(k for k in ['FE', 'BE/CLI', 'Data', 'Integrations/Runtime'] if k not in layers) or 'none'})",
        "",
        "## Folder tree (depth ≤ 3)",
        "```",
        *build_tree(repo, files, line_counts),
        "```",
    ]
    if docs:
        out += ["", "## Docs & planning files (potential PRDs / specs)", *cap_list(docs, 20, "docs")]
    if manifests:
        out += ["", "## Manifests & dependencies", *cap_list(manifests, 30, "manifest lines")]
    if entries or route_hits:
        out += ["", "## Entry points, routes & CLI commands"]
        if entries:
            out.append("- Candidate entry files: " + cap_inline(entries, 15))
        out.extend(cap_list(route_hits, 30, "routes/commands"))
    if schema_files or schema_summaries:
        out += ["", "## Schema, migrations & models"]
        if schema_files:
            out.append("- Files: " + cap_inline([f"`{s}`" for s in schema_files], 15))
        out.extend(cap_list(schema_summaries, 25, "tables/models"))
    if env_example_keys or env_code_keys:
        out += ["", "## Env / config keys (names only)"]
        out.extend(cap_list(env_example_keys, 10, "env files"))
        if env_code_keys:
            out.append("- Referenced in code: " + cap_inline(sorted(env_code_keys), 30))
    if ci_deploy:
        out += ["", "## CI, deploy & tooling files", "- " + cap_inline(ci_deploy, 20)]

    result = "\n".join(out) + "\n"
    if len(sys.argv) == 3:
        dest = Path(sys.argv[2])
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(result, encoding="utf-8")
        print(f"wrote {dest} ({len(result)//1024 or 1} KB, {result.count(chr(10))} lines; {total_src_files} src files, ~{total_src_loc} LOC)")
    else:
        sys.stdout.write(result)


if __name__ == "__main__":
    main()
