from __future__ import annotations


class DebugManager:
    """Хранит состояние режима дебага в памяти процесса."""

    def __init__(self) -> None:
        self.enabled: bool = False

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled


debug_manager = DebugManager()
