"""Extract semantic sections from arXiv LaTeX sources."""
from .models import Categories, DEFAULT_CATEGORIES, Section
from .parser import extract_sections, find_sections
from .source import flatten, read_archive, read_concatenated

__all__ = [
    "Categories",
    "DEFAULT_CATEGORIES",
    "Section",
    "extract_sections",
    "find_sections",
    "flatten",
    "read_archive",
    "read_concatenated",
    "sectionize",
]

__version__ = "0.1.0"


def sectionize(src, *, kinds=None, categories=None, min_body_chars=40, nested_bodies=True):
    """One-shot: read an arXiv source archive (tar.gz/gz/path/str/bytes) and return sections.

    >>> sections = sectionize("paper.tar.gz", kinds="future_work")
    >>> for s in sections:
    ...     print(s.title, len(s.body))
    """
    tex = read_concatenated(src)
    if kinds is not None:
        return find_sections(
            tex,
            kinds,
            categories=categories,
            min_body_chars=min_body_chars,
            nested_bodies=nested_bodies,
        )
    return extract_sections(
        tex,
        categories=categories,
        min_body_chars=min_body_chars,
        nested_bodies=nested_bodies,
    )
