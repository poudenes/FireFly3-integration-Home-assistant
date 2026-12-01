"""Firefly III Overview: accounts, piggy banks and subscriptions as sensors."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_TOKEN, CONF_URL, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import FireflyApi
from .const import CONF_ACCOUNTS, CONF_BILLS, CONF_PIGGY_BANKS, DOMAIN, LEGACY_TOKEN_KEYS
from .coordinator import FireflyConfigEntry, FireflyCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]

# Entity ID renames for 2.0.0 (Dutch -> English), per kind and sensor key:
# kind: (old device prefix, new device prefix, {key: (old suffix, new suffix)})
_RENAMES: dict[str, tuple[str, str, dict[str, tuple[str, str]]]] = {
    CONF_ACCOUNTS: ("rekening_", "account_", {"balance": ("_saldo", "_balance")}),
    CONF_PIGGY_BANKS: (
        "spaarpot_",
        "piggy_bank_",
        {
            "current_amount": ("_gespaard", "_saved"),
            "target_amount": ("_doel", "_target"),
            "left_to_save": ("_nog_te_sparen", "_left_to_save"),
            "percentage": ("_voortgang", "_progress"),
        },
    ),
    CONF_BILLS: (
        "abonnement_",
        "subscription_",
        {
            "status": ("_status", "_status"),
            "expected": ("_verwachte_datum", "_expected_date"),
            "paid_date": ("_betaald_op", "_paid_on"),
            "paid_amount": ("_betaald_bedrag", "_amount_paid"),
            "expected_amount": ("_verwacht_bedrag", "_expected_amount"),
        },
    ),
}


def _english_entity_id(entry_id: str, unique_id: str, entity_id: str) -> str | None:
    """New English entity ID for an entity that still has its default Dutch ID, else None."""
    if unique_id == f"{entry_id}_total_balance":
        return (
            "sensor.firefly_iii_total_balance"
            if entity_id == "sensor.firefly_iii_totaal_saldo"
            else None
        )
    rest = unique_id.removeprefix(f"{entry_id}_")
    for kind, (old_prefix, new_prefix, keys) in _RENAMES.items():
        if not rest.startswith(f"{kind}_"):
            continue
        _item_id, _, key = rest.removeprefix(f"{kind}_").partition("_")
        if key not in keys:
            return None
        old_suffix, new_suffix = keys[key]
        object_id = entity_id.removeprefix("sensor.")
        if not (object_id.startswith(old_prefix) and object_id.endswith(old_suffix)):
            return None  # renamed by the user or not a default ID: leave it alone
        middle = object_id[len(old_prefix) : len(object_id) - len(old_suffix)]
        if not middle:
            return None
        return f"sensor.{new_prefix}{middle}{new_suffix}"
    return None


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate old config entries."""
    if entry.version > 1:
        return False  # downgrade from a future version

    if entry.minor_version < 2:
        # 2.0.0: rename default Dutch entity IDs to English, keeping their history.
        ent_reg = er.async_get(hass)
        for ent in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
            new_id = _english_entity_id(entry.entry_id, ent.unique_id, ent.entity_id)
            if not new_id or new_id == ent.entity_id:
                continue
            if ent_reg.async_is_registered(new_id) or hass.states.get(new_id):
                _LOGGER.warning("Not renaming %s: %s already exists", ent.entity_id, new_id)
                continue
            _LOGGER.info("Renaming %s to %s", ent.entity_id, new_id)
            ent_reg.async_update_entity(ent.entity_id, new_entity_id=new_id)
        hass.config_entries.async_update_entry(entry, minor_version=2)

    return True


def _remove_unselected_devices(hass: HomeAssistant, entry: FireflyConfigEntry) -> None:
    """Remove devices (and their sensors) that are no longer selected."""
    eid = entry.entry_id
    wanted = {eid}
    keep_all: list[str] = []  # types without a selection: keep everything
    for kind in (CONF_ACCOUNTS, CONF_PIGGY_BANKS, CONF_BILLS):
        if selected := entry.options.get(kind, []):
            wanted |= {f"{eid}_{kind}_{i}" for i in selected}
        else:
            keep_all.append(f"{eid}_{kind}_")

    def _keep(ident: str) -> bool:
        return ident in wanted or any(ident.startswith(p) for p in keep_all)

    dev_reg = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(dev_reg, eid):
        if not any(d == DOMAIN and _keep(i) for d, i in device.identifiers):
            dev_reg.async_update_device(device.id, remove_config_entry_id=eid)


@callback
def _ensure_token(hass: HomeAssistant, entry: FireflyConfigEntry) -> str | None:
    """Return the token; move a token stored under another key to api_token."""
    if token := entry.data.get(CONF_API_TOKEN):
        return token
    for key in LEGACY_TOKEN_KEYS:
        if token := entry.data.get(key):
            data = {k: v for k, v in entry.data.items() if k not in LEGACY_TOKEN_KEYS}
            data[CONF_API_TOKEN] = token
            hass.config_entries.async_update_entry(entry, data=data)
            return token
    return None


async def async_setup_entry(hass: HomeAssistant, entry: FireflyConfigEntry) -> bool:
    if not (token := _ensure_token(hass, entry)):
        raise ConfigEntryAuthFailed("No token is stored for Firefly III")
    session = async_get_clientsession(hass, verify_ssl=entry.data.get(CONF_VERIFY_SSL, True))
    api = FireflyApi(session, entry.data[CONF_URL], token)
    coordinator = FireflyCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    _remove_unselected_devices(hass, entry)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload(hass: HomeAssistant, entry: FireflyConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FireflyConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
