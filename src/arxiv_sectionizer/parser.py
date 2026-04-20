"""Extract sections from LaTeX source text."""
from __future__ import annotations

import re

from .models import Categories, DEFAULT_CATEGORIES, Section

_LEVELS = {
    "chapter": 0,
    "section": 1,
    "subsection": 2,
    "subsubsection": 3,
    "paragraph": 4,
    "subparagraph": 5,
}

# Matches \section*?[short]{title with up to one level of nested braces}
_SECTION_RE = re.compile(
    r"\\(chapter|section|subsection|subsubsection|paragraph|subparagraph)\*?"
    r"\s*(?:\[[^\]]*\])?"
    r"\s*\{((?:[^{}]|\{[^{}]*\})*)\}",
    re.IGNORECASE,
)
_COMMENT_RE = re.compile(r"(?<!\\)%.*$", re.MULTILINE)
_WHITESPACE_RE = re.compile(r"\s+")


def extract_sections(
    tex: str,
    *,
    categories: Categories | None = None,
    min_body_chars: int = 40,
    only_classified: bool = False,
    nested_bodies: bool = True,
) -> list[Section]:
    """Return all sections (or only those matching a category) in source order.

    - `categories`: override defaults (future_work, limitations, ...). None = defaults.
    - `min_body_chars`: drop sections whose body is shorter than this after stripping.
    - `only_classified`: if True, drop sections that don't match any category.
    - `nested_bodies`: if True (default), a section's body extends until the next header at
      the same or higher level, so a \\section includes all its \\subsections. If False,
      the body ends at the next header of any level.
    """
    cats = categories or DEFAULT_CATEGORIES
    cleaned = _COMMENT_RE.sub("", tex)
    matches = list(_SECTION_RE.finditer(cleaned))
    levels = [_LEVELS.get(m.group(1).lower(), 99) for m in matches]
    out: list[Section] = []
    for i, m in enumerate(matches):
        level = levels[i]
        raw_title = m.group(2).strip()
        title = _clean_title(raw_title)
        start = m.end()
        if nested_bodies:
            end = len(cleaned)
            for j in range(i + 1, len(matches)):
                if levels[j] <= level:
                    end = matches[j].start()
                    break
        else:
            end = matches[i + 1].start() if i + 1 < len(matches) else len(cleaned)
        body = cleaned[start:end].strip()
        if len(body) < min_body_chars:
            continue
        kind = cats.classify(title)
        if only_classified and kind is None:
            continue
        out.append(
            Section(
                title=title,
                body=body,
                level=level,
                kind=kind,
                start=start,
                end=end,
            )
        )
    return out


def find_sections(
    tex: str,
    kinds: str | tuple[str, ...],
    *,
    categories: Categories | None = None,
    min_body_chars: int = 40,
    nested_bodies: bool = True,
) -> list[Section]:
    """Extract sections matching one or more category keys (e.g. 'future_work')."""
    want = (kinds,) if isinstance(kinds, str) else tuple(kinds)
    sections = extract_sections(
        tex,
        categories=categories,
        min_body_chars=min_body_chars,
        only_classified=True,
        nested_bodies=nested_bodies,
    )
    return [s for s in sections if s.kind in want]


def _clean_title(title: str) -> str:
    """Strip inline LaTeX commands from a section title so classification hits."""
    title = re.sub(r"\\[a-zA-Z]+\*?\s*\{([^{}]*)\}", r"\1", title)
    title = re.sub(r"\\[a-zA-Z]+\*?\b", "", title)
    title = title.replace("{", "").replace("}", "")
    return _WHITESPACE_RE.sub(" ", title).strip()
