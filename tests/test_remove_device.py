"""Deleting devices of items that no longer exist in Firefly III."""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.firefly3 import async_remove_config_entry_device
from custom_components.firefly3.const import DOMAIN
from custom_components.firefly3.coordinator import FireflyData


def _entry(hass: HomeAssistant, data: FireflyData | None) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data={"url": "http://firefly.test", "api_token": "x"})
    entry.add_to_hass(hass)
    if data is not None:
        entry.runtime_data = SimpleNamespace(data=data)
    return entry


def _device(hass: HomeAssistant, entry: MockConfigEntry, ident: str) -> dr.DeviceEntry:
    return dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, ident)})


DATA = FireflyData(
    accounts={"1": {}}, piggy_banks={"7": {}}, bills={"3": {}},
    period_start=date(2026, 12, 1), period_end=date(2026, 12, 31),
)


async def test_existing_items_are_protected(hass: HomeAssistant) -> None:
    entry = _entry(hass, DATA)
    eid = entry.entry_id
    for ident in (f"{eid}_accounts_1", f"{eid}_piggy_banks_7", f"{eid}_bills_3"):
        assert await async_remove_config_entry_device(hass, entry, _device(hass, entry, ident)) is False


async def test_deleted_items_can_be_removed(hass: HomeAssistant) -> None:
    entry = _entry(hass, DATA)
    eid = entry.entry_id
    for ident in (f"{eid}_accounts_2", f"{eid}_piggy_banks_8", f"{eid}_bills_4"):
        assert await async_remove_config_entry_device(hass, entry, _device(hass, entry, ident)) is True


async def test_main_device_is_protected(hass: HomeAssistant) -> None:
    entry = _entry(hass, DATA)
    assert await async_remove_config_entry_device(hass, entry, _device(hass, entry, entry.entry_id)) is False


async def test_not_loaded_entry_allows_item_devices_only(hass: HomeAssistant) -> None:
    entry = _entry(hass, None)
    eid = entry.entry_id
    assert await async_remove_config_entry_device(hass, entry, _device(hass, entry, f"{eid}_accounts_1")) is True
    assert await async_remove_config_entry_device(hass, entry, _device(hass, entry, eid)) is False
