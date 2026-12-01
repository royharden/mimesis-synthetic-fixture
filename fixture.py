"""Reproducible synthetic retrieval input; no model evaluation."""

import argparse
import json
from collections.abc import Callable
from typing import Protocol, TypedDict

from mimesis import Locale, Text


class WordProvider(Protocol):
    def words(self, quantity: int) -> list[str]: ...


class Record(TypedDict):
    id: str
    words: list[str]


def generate(
    *, seed: int, count: int, locale: str = "en",
    provider_factory: Callable[..., WordProvider] = Text,
) -> list[Record]:
    """Construct one fresh seeded provider and take three words per record."""
    if type(seed) is not int:
        raise ValueError("seed must be an integer (not bool)")
    if type(count) is not int or not 0 <= count <= 100:
        raise ValueError("count must be an integer in 0..100 (not bool)")
    if not isinstance(locale, str) or locale != "en":
        raise ValueError("locale must be en")
    provider = provider_factory(Locale.EN, seed=seed)
    return [
        {"id": f"doc-{index:04d}", "words": provider.words(quantity=3)}
        for index in range(1, count + 1)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--count", required=True, type=int)
    parser.add_argument("--locale", required=True, choices=["en"])
    args = parser.parse_args()
    try:
        records = generate(seed=args.seed, count=args.count, locale=args.locale)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(records, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
