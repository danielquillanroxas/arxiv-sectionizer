from dataclasses import dataclass, field


@dataclass(frozen=True)
class Section:
    title: str
    body: str
    level: int
    kind: str | None
    start: int
    end: int


@dataclass
class Categories:
    """Map from category key -> tuple of lowercase substrings matched against section titles.

    The first matching category (in iteration order) wins, so order from most-specific to
    least-specific when overriding.
    """

    mapping: dict[str, tuple[str, ...]] = field(
        default_factory=lambda: {
            "future_work": ("future work", "future direction", "future research", "outlook"),
            "limitations": ("limitation", "failure case", "failure mode"),
            "conclusion": ("conclusion", "concluding remark"),
            "discussion": ("discussion",),
            "related_work": ("related work", "prior work", "background"),
            "introduction": ("introduction",),
            "abstract": ("abstract",),
            "methods": ("method", "approach", "proposed"),
            "results": ("result", "evaluation", "experiment"),
        }
    )

    def classify(self, title: str) -> str | None:
        low = title.lower()
        for kind, needles in self.mapping.items():
            if any(n in low for n in needles):
                return kind
        return None


DEFAULT_CATEGORIES = Categories()
