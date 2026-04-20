"""CLI: arxiv-sectionize <path> [--kind future_work,limitations] [--json] [--min-chars N]."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import sectionize


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="arxiv-sectionize",
        description="Extract semantic sections from an arXiv LaTeX source archive.",
    )
    p.add_argument("source", help="Path to a tar.gz, .gz, or raw .tex file.")
    p.add_argument(
        "--kind",
        help="Comma-separated category keys to keep (e.g. future_work,limitations). "
        "Omit to return every section.",
    )
    p.add_argument(
        "--min-chars",
        type=int,
        default=40,
        help="Drop sections whose body is shorter than this (default: 40).",
    )
    p.add_argument("--json", action="store_true", help="Emit JSON instead of text.")
    p.add_argument(
        "--titles-only",
        action="store_true",
        help="Print only the section titles (one per line).",
    )
    args = p.parse_args(argv)

    kinds = tuple(k.strip() for k in args.kind.split(",")) if args.kind else None
    sections = sectionize(args.source, kinds=kinds, min_body_chars=args.min_chars)

    if args.json:
        json.dump([asdict(s) for s in sections], sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0

    if args.titles_only:
        for s in sections:
            kind = f"[{s.kind}] " if s.kind else ""
            print(f"{kind}{s.title}")
        return 0

    for i, s in enumerate(sections):
        tag = f" ({s.kind})" if s.kind else ""
        header = f"=== [{i}] {s.title}{tag} (level={s.level}, {len(s.body)} chars) ==="
        print(header)
        print(s.body)
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
