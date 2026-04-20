from arxiv_sectionizer import Categories, extract_sections, find_sections
from arxiv_sectionizer.parser import _clean_title

SAMPLE = r"""
\documentclass{article}
\begin{document}

\section{Introduction}
We introduce a thing. It is very nice and the body is long enough to pass the min chars filter.

\section{Related Work}
Prior work did X, Y, Z. This section also needs enough body to pass the minimum character threshold.

\section*{Method}
We propose a method. Details follow with enough text to pass the filter easily.

\subsection{Architecture}
The architecture is a stack of blocks. It must also exceed forty characters minimum.

\section{Results}
Numbers are good. This sentence pads the body beyond the forty-char floor.

\section{Discussion and Future Work}
We plan to extend this to more languages in the future. More padding here for safety.

\section{Limitations}
Our method fails on short inputs. Additional padding text to satisfy minimum length.

\section{Conclusion}
We did the thing. Extra characters here to meet the default minimum-body threshold.

\end{document}
""".strip()


def test_extracts_all_top_level_sections():
    secs = extract_sections(SAMPLE)
    titles = [s.title for s in secs]
    assert "Introduction" in titles
    assert "Related Work" in titles
    assert "Method" in titles
    assert "Architecture" in titles
    assert "Conclusion" in titles


def test_classifies_known_categories():
    secs = extract_sections(SAMPLE)
    by_kind = {s.kind: s.title for s in secs if s.kind}
    assert by_kind.get("introduction") == "Introduction"
    assert by_kind.get("related_work") == "Related Work"
    assert by_kind.get("conclusion") == "Conclusion"
    assert by_kind.get("limitations") == "Limitations"
    assert "Discussion and Future Work" in {s.title for s in secs if s.kind == "future_work"}


def test_find_sections_filters():
    fw = find_sections(SAMPLE, "future_work")
    assert len(fw) == 1
    assert "future" in fw[0].title.lower()


def test_find_sections_multiple_kinds():
    hits = find_sections(SAMPLE, ("future_work", "limitations", "conclusion"))
    kinds = {s.kind for s in hits}
    assert kinds == {"future_work", "limitations", "conclusion"}


def test_levels_reflect_latex_commands():
    secs = extract_sections(SAMPLE)
    section_levels = {s.title: s.level for s in secs}
    assert section_levels["Introduction"] == 1
    assert section_levels["Architecture"] == 2


def test_starred_sections_are_captured():
    secs = extract_sections(SAMPLE)
    assert any(s.title == "Method" for s in secs)


def test_min_body_chars_filters_short():
    short = r"\section{Intro}\nhi\section{Body}\nok"
    secs = extract_sections(short, min_body_chars=40)
    assert secs == []


def test_only_classified_drops_unknown():
    tex = r"""
\section{Acknowledgements}
Thanks to everyone, this is just padding to pass the length filter easily.

\section{Future Work}
We will extend our approach in the following ways, with enough body to pass.
""".strip()
    secs = extract_sections(tex, only_classified=True)
    assert len(secs) == 1
    assert secs[0].kind == "future_work"


def test_custom_categories_override_defaults():
    cats = Categories(mapping={"ack": ("acknowledg",)})
    tex = r"""
\section{Acknowledgements}
Thanks to all the reviewers for their extensive and helpful feedback on drafts.
""".strip()
    secs = extract_sections(tex, categories=cats, only_classified=True)
    assert len(secs) == 1
    assert secs[0].kind == "ack"


def test_comments_are_stripped_before_parsing():
    tex = r"""
% \section{Ghost Section}
\section{Real Section}
Actual body that needs enough length to pass the minimum filter threshold.
""".strip()
    secs = extract_sections(tex)
    titles = [s.title for s in secs]
    assert "Ghost Section" not in titles
    assert "Real Section" in titles


def test_nested_braces_in_title():
    assert _clean_title(r"Foo \textbf{Bar} Baz") == "Foo Bar Baz"


def test_title_with_optional_short_title():
    tex = r"""
\section[Short]{A Much Longer Full Title About Future Work}
We will do more things. Padding to pass the minimum body length threshold.
""".strip()
    secs = extract_sections(tex)
    assert secs[0].title.startswith("A Much Longer")
    assert secs[0].kind == "future_work"


def test_section_offsets_are_in_bounds():
    secs = extract_sections(SAMPLE)
    for s in secs:
        assert 0 <= s.start < s.end <= len(SAMPLE) + 10


def test_nested_bodies_include_subsections():
    tex = r"""
\section{Discussion}
\subsection{Findings}
We find that our approach works well, with enough padding text to pass the filter.
\subsection{Threats}
Some threats to validity apply here, and this body has enough characters to pass.

\section{Conclusion}
We conclude, adding enough characters so the conclusion body passes the filter.
""".strip()
    disc = [s for s in extract_sections(tex) if s.title == "Discussion"]
    assert len(disc) == 1
    assert "Findings" in disc[0].body
    assert "Threats" in disc[0].body
    assert "We conclude" not in disc[0].body


def test_flat_bodies_stop_at_any_header():
    tex = r"""
\section{Discussion}
\subsection{Findings}
We find that our approach works well, with enough padding text to pass the filter.
""".strip()
    disc_flat = [s for s in extract_sections(tex, nested_bodies=False) if s.title == "Discussion"]
    assert disc_flat == [] or "Findings" not in disc_flat[0].body
