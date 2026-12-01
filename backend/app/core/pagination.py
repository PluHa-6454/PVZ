from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Page:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def paginate(items: list, page: int, page_size: int) -> tuple[list, int, int]:
    page = max(1, page)
    page_size = min(max(1, page_size), 1000)
    total = len(items)
    start = (page - 1) * page_size
    pages = (total + page_size - 1) // page_size if total else 0
    return items[start : start + page_size], total, pages
