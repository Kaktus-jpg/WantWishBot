from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Protocol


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


def apply_on_subset(
    items: Sequence[Any],
    is_visible: Callable[[Any], bool],
    operation: Callable[[list[Any]], bool],
) -> bool:
    """Применяет перестановку только к видимым элементам.

    Скрытые элементы сохраняют свои места, видимые занимают свободные слоты
    в новом порядке, после чего позиции нормализуются 0..N-1.
    """
    visible = [item for item in items if is_visible(item)]
    if len(visible) < 2:
        return False
    slots = [i for i, item in enumerate(items) if is_visible(item)]
    if not operation(visible):
        return False
    new_visible = sorted(visible, key=lambda item: item.position)
    result = list(items)
    for slot, item in zip(slots, new_visible, strict=True):
        result[slot] = item
    for i, item in enumerate(result):
        item.position = i
    return True
