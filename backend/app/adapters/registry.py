"""Explicit allow-list registry for verified platform adapters."""
from app.adapters.base import PlatformAdapter


class AdapterRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, PlatformAdapter] = {}

    def register(self, adapter: PlatformAdapter) -> None:
        platform_id = adapter.platform_id.strip().lower()
        if not platform_id:
            raise ValueError("Adapter platform_id cannot be empty.")
        if platform_id in self._adapters:
            raise ValueError(f"An adapter is already registered for {platform_id}.")
        self._adapters[platform_id] = adapter

    def get(self, platform_id: str) -> PlatformAdapter | None:
        return self._adapters.get(platform_id.strip().lower())

    def is_available(self, platform_id: str) -> bool:
        return self.get(platform_id) is not None

    def available_platforms(self) -> tuple[str, ...]:
        return tuple(sorted(self._adapters))


# Empty by default. A platform is unavailable until a reviewed, configured,
# tested adapter is explicitly registered by application startup.
adapter_registry = AdapterRegistry()
