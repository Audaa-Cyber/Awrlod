import pytest

from app.adapters.registry import AdapterRegistry


class FakeAdapter:
    platform_id = "youtube"
    display_name = "YouTube"


def test_registry_starts_empty_and_platforms_are_unavailable():
    registry = AdapterRegistry()
    assert registry.available_platforms() == ()
    assert registry.is_available("youtube") is False


def test_register_adapter_enables_exact_platform():
    registry = AdapterRegistry()
    adapter = FakeAdapter()
    registry.register(adapter)
    assert registry.get("YOUTUBE") is adapter
    assert registry.is_available("youtube") is True
    assert registry.available_platforms() == ("youtube",)


def test_duplicate_adapter_registration_is_rejected():
    registry = AdapterRegistry()
    registry.register(FakeAdapter())
    with pytest.raises(ValueError, match="already registered"):
        registry.register(FakeAdapter())


def test_empty_platform_id_is_rejected():
    registry = AdapterRegistry()
    adapter = FakeAdapter()
    adapter.platform_id = "  "
    with pytest.raises(ValueError, match="cannot be empty"):
        registry.register(adapter)
