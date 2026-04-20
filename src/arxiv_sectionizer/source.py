"""Read arXiv LaTeX source archives and flatten \\input/\\include includes."""
from __future__ import annotations

import gzip
import io
import re
import tarfile
from pathlib import Path
from typing import Union

_INPUT_RE = re.compile(r"\\(?:input|include|subfile)\s*\{([^{}]+)\}")
_DOCCLASS_RE = re.compile(r"\\documentclass\b")

Source = Union[str, bytes, Path]


def read_archive(src: Source) -> dict[str, str]:
    """Return mapping of .tex filename -> content from a tar.gz, single .gz, or raw .tex.

    - tar.gz: extracts every .tex member.
    - .gz:    decompresses as a single "main.tex".
    - bytes starting with %PDF-: returns empty dict (no LaTeX source).
    - str without a path separator and containing LaTeX: treated as raw .tex body.
    """
    data = _coerce_bytes(src)
    if not data:
        return {}
    if data.startswith(b"%PDF-"):
        return {}

    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            out: dict[str, str] = {}
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                if not member.name.lower().endswith(".tex"):
                    continue
                f = tf.extractfile(member)
                if f is None:
                    continue
                out[member.name] = f.read().decode("utf-8", errors="ignore")
            return out
    except tarfile.ReadError:
        pass

    try:
        return {"main.tex": gzip.decompress(data).decode("utf-8", errors="ignore")}
    except (OSError, gzip.BadGzipFile):
        pass

    try:
        text = data.decode("utf-8", errors="ignore")
    except UnicodeDecodeError:
        return {}
    if "\\documentclass" in text or "\\section" in text or "\\begin{document}" in text:
        return {"main.tex": text}
    return {}


def flatten(files: dict[str, str], entry: str | None = None) -> str:
    """Resolve \\input{...}/\\include{...} starting from entry (auto-detected if None).

    Returns a single concatenated string with includes inlined. Missing includes are left
    as-is so downstream regex still scans them. Cycles are broken via a visited set.
    Any files not reached via the include chain are appended so no content is lost.
    """
    if not files:
        return ""
    index = _build_index(files)
    entry = entry or _pick_entry(files)
    if entry is None:
        return "\n\n".join(files.values())

    visited: set[str] = set()

    def resolve(name: str) -> str:
        key = _lookup(name, index)
        if key is None or key in visited:
            return ""
        visited.add(key)
        text = files[key]
        return _INPUT_RE.sub(lambda m: resolve(m.group(1)) or m.group(0), text)

    primary = resolve(entry)
    leftovers = [text for key, text in files.items() if key not in visited]
    if not leftovers:
        return primary
    return "\n\n".join([primary, *leftovers])


def read_concatenated(src: Source) -> str:
    """Convenience: read_archive + flatten in one call."""
    return flatten(read_archive(src))


def _coerce_bytes(src: Source) -> bytes:
    if isinstance(src, bytes):
        return src
    if isinstance(src, Path):
        try:
            return src.read_bytes()
        except OSError:
            return b""
    if isinstance(src, str):
        p = Path(src)
        if p.exists():
            try:
                return p.read_bytes()
            except OSError:
                return b""
        return src.encode("utf-8")
    raise TypeError(f"unsupported source type: {type(src)!r}")


def _build_index(files: dict[str, str]) -> dict[str, str]:
    """Lowercased basename/stem -> actual key, for fuzzy \\input lookup."""
    idx: dict[str, str] = {}
    for key in files:
        lower = key.lower()
        idx.setdefault(lower, key)
        stem = Path(key).name.lower()
        idx.setdefault(stem, key)
        idx.setdefault(Path(stem).stem, key)
    return idx


def _lookup(name: str, index: dict[str, str]) -> str | None:
    candidates = [name, f"{name}.tex", Path(name).name, f"{Path(name).name}.tex", Path(name).stem]
    for c in candidates:
        hit = index.get(c.lower())
        if hit:
            return hit
    return None


def _pick_entry(files: dict[str, str]) -> str | None:
    """Heuristic for the main file:
    1) among files with \\documentclass, prefer the one with the most \\input/\\include/\\subfile
       calls (template files tend to have \\documentclass but no includes);
    2) fall back to \\documentclass + longest length;
    3) fall back to any file with the most includes;
    4) fall back to the longest file.
    """
    if not files:
        return None

    def include_count(text: str) -> int:
        return len(_INPUT_RE.findall(text))

    with_docclass = [k for k, v in files.items() if _DOCCLASS_RE.search(v)]
    if with_docclass:
        doc_with_includes = [k for k in with_docclass if include_count(files[k]) > 0]
        if doc_with_includes:
            return max(doc_with_includes, key=lambda k: include_count(files[k]))
        return max(with_docclass, key=lambda k: len(files[k]))

    any_with_includes = [k for k, v in files.items() if include_count(v) > 0]
    if any_with_includes:
        return max(any_with_includes, key=lambda k: include_count(files[k]))
    return max(files, key=lambda k: len(files[k]))
