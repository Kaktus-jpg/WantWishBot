from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class HasPosition(Protocol):
    position: int


def swap_positions(
    items: Sequence[HasPosition], target_idx: int, direction: str
) -> bool:
    """Нормализует позиции 0..N-1 и меняет target_idx с соседом вверх/вниз."""
    if len(items) < 2 or target_idx < 0 or target_idx >= len(items):
        return False

    for i, item in enumerate(items):
        item.position = i

    if direction == "up" and target_idx > 0:
        items[target_idx].position, items[target_idx - 1].position = (
            items[target_idx - 1].position,
            items[target_idx].position,
        )
        return True

    if direction == "down" and target_idx < len(items) - 1:
        items[target_idx].position, items[target_idx + 1].position = (
            items[target_idx + 1].position,
            items[target_idx].position,
        )
        return True

    return False


def move_to_position(
    items: Sequence[HasPosition], target_idx: int, new_idx: int
) -> bool:
    """Перемещает элемент с target_idx на new_idx и нормализует позиции 0..N-1."""
    if len(items) < 2 or target_idx < 0 or target_idx >= len(items):
        return False
    clamped = max(0, min(new_idx, len(items) - 1))
    if clamped == target_idx:
        return False
    ordered = list(items)
    moved = ordered.pop(target_idx)
    ordered.insert(clamped, moved)
    for i, item in enumerate(ordered):
        item.position = i
    return True
