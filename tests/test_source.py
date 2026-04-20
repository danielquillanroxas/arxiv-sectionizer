import gzip
import io
import tarfile

from arxiv_sectionizer import flatten, read_archive, read_concatenated


def _make_targz(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, content in files.items():
            data = content.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def test_read_archive_single_tex_from_targz():
    tex = r"\documentclass{article}\section{X} body"
    data = _make_targz({"main.tex": tex})
    files = read_archive(data)
    assert "main.tex" in files
    assert "\\section{X}" in files["main.tex"]


def test_read_archive_skips_non_tex_members():
    data = _make_targz({"main.tex": r"\section{A} body", "figure.png.txt": "noise"})
    files = read_archive(data)
    assert set(files) == {"main.tex"}


def test_read_archive_pdf_only_returns_empty():
    assert read_archive(b"%PDF-1.4 stuff") == {}


def test_read_archive_single_gz():
    tex = r"\documentclass{article}\section{X} body"
    data = gzip.compress(tex.encode("utf-8"))
    files = read_archive(data)
    assert files == {"main.tex": tex}


def test_read_archive_raw_tex_string():
    tex = r"\documentclass{article}\section{X} body"
    files = read_archive(tex)
    assert files == {"main.tex": tex}


def test_flatten_resolves_input():
    files = {
        "main.tex": r"\documentclass{article}\begin{document}\input{intro}\input{conclusion}\end{document}",
        "intro.tex": r"\section{Introduction} hello",
        "conclusion.tex": r"\section{Conclusion} bye",
    }
    out = flatten(files)
    assert "\\section{Introduction}" in out
    assert "\\section{Conclusion}" in out


def test_flatten_handles_include_and_subfile():
    files = {
        "main.tex": r"\documentclass{article}\include{a}\subfile{b}",
        "a.tex": r"\section{A} body",
        "b.tex": r"\section{B} body",
    }
    out = flatten(files)
    assert "\\section{A}" in out
    assert "\\section{B}" in out


def test_flatten_leaves_unresolved_input_in_place():
    files = {"main.tex": r"\documentclass{article}\input{missing}\section{X}"}
    out = flatten(files)
    assert "\\input{missing}" in out
    assert "\\section{X}" in out


def test_flatten_breaks_cycles():
    files = {
        "main.tex": r"\documentclass{article}\input{a}",
        "a.tex": r"\input{b}\section{A} body",
        "b.tex": r"\input{a}\section{B} body",
    }
    out = flatten(files)
    assert "\\section{A}" in out
    assert "\\section{B}" in out


def test_flatten_picks_docclass_entry_and_appends_unvisited():
    files = {
        "appendix.tex": r"\section{Appendix} body",
        "main.tex": r"\documentclass{article}\section{Main} body",
    }
    out = flatten(files)
    main_pos = out.index("\\section{Main}")
    appendix_pos = out.index("\\section{Appendix}")
    assert main_pos < appendix_pos


def test_flatten_prefers_docclass_file_that_has_includes():
    """Template files carry \\documentclass but no \\input — main.tex should still win."""
    files = {
        "styles/template.tex": r"\documentclass{article} \usepackage{stuff} " + "x" * 5000,
        "paper.tex": r"""\documentclass{article}\input{intro}\input{body}""",
        "intro.tex": r"\section{Introduction} this is the real content of the paper",
        "body.tex":  r"\section{Conclusion} we conclude with enough body to count",
    }
    out = flatten(files)
    intro_pos = out.index("\\section{Introduction}")
    concl_pos = out.index("\\section{Conclusion}")
    template_pos = out.find("usepackage{stuff}")
    assert intro_pos < concl_pos
    assert template_pos == -1 or intro_pos < template_pos


def test_read_concatenated_end_to_end():
    tex = r"\documentclass{article}\section{Conclusion} done"
    data = _make_targz({"main.tex": tex})
    out = read_concatenated(data)
    assert "\\section{Conclusion}" in out
