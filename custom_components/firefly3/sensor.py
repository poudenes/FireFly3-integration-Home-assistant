"""Sensors for Firefly III Overview."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import CONF_URL, PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, MANUFACTURER, SUBSCRIPTION_STATES
from .coordinator import FireflyConfigEntry, FireflyCoordinator


# ---------- helpers ----------

def _num(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return None


def _date(value: Any) -> date | None:
    if not value:
        return None
    return dt_util.parse_date(str(value)[:10])


def _piggy_percentage(a: dict) -> float | None:
    """Progress in %; calculated when Firefly III doesn't send it (e.g. nothing saved yet)."""
    if (pct := _num(a.get("percentage"))) is not None:
        return pct
    target = _num(a.get("target_amount"))
    if not target:
        return None
    return round((_num(a.get("current_amount")) or 0) / target * 100, 2)


def _bill_info(bill: dict) -> dict[str, Any]:
    """Determine status, expected date and payment within the current month."""
    a = bill.get("attributes", {})
    today = dt_util.now().date()
    pay_dates = sorted(d for d in (_date(x) for x in a.get("pay_dates") or []) if d)
    paid = sorted(bill.get("paid", []), key=lambda p: p.get("date") or "")
    last = paid[-1] if paid else None

    if not a.get("active", True):
        status = "inactive"
    elif last:
        status = "paid"
    elif pay_dates:
        status = "overdue" if pay_dates[0] < today else "open"
    else:
        status = "not_this_month"

    return {
        "status": status,
        "expected": pay_dates[0] if pay_dates else _date(a.get("next_expected_match")),
        "next_expected": _date(a.get("next_expected_match")),
        "paid_date": _date(last["date"]) if last else None,
        "paid_amount": last["amount"] if last else None,
        "paid_count": len(paid),
    }


# ---------- setup ----------

async def async_setup_entry(
    hass: HomeAssistant, entry: FireflyConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    async_add_entities([TotalBalanceSensor(coordinator)])

    @callback
    def _add_new() -> None:
        """Add sensors for new accounts, piggy banks and subscriptions."""
        data = coordinator.data
        if data is None:
            return
        new: list[SensorEntity] = []
        for acc_id in data.accounts:
            if (key := f"a{acc_id}") not in known:
                known.add(key)
                new.append(AccountBalanceSensor(coordinator, acc_id))
        for pig_id in data.piggy_banks:
            if (key := f"p{pig_id}") not in known:
                known.add(key)
                new.extend(PiggySensor(coordinator, pig_id, *d) for d in PIGGY_SENSORS)
        for bill_id in data.bills:
            if (key := f"b{bill_id}") not in known:
                known.add(key)
                new.extend(
                    [
                        SubscriptionStatusSensor(coordinator, bill_id),
                        SubscriptionDateSensor(coordinator, bill_id, "expected", "Expected date", "mdi:calendar-clock"),
                        SubscriptionPaidTextSensor(coordinator, bill_id, "paid_date", "Paid on", "mdi:calendar-check"),
                        SubscriptionPaidTextSensor(coordinator, bill_id, "paid_amount", "Amount paid", "mdi:cash-check"),
                        SubscriptionAmountSensor(coordinator, bill_id, "expected_amount", "Expected amount"),
                    ]
                )
        if new:
            async_add_entities(new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


# ---------- base classes ----------

class FireflyItemSensor(CoordinatorEntity[FireflyCoordinator], SensorEntity):
    """Sensor that belongs to one account, piggy bank or subscription."""

    _attr_has_entity_name = True
    _kind = ""          # attribute name in FireflyData
    _model = ""         # also the prefix of the device name
    _url_path: str | None = None

    def __init__(self, coordinator: FireflyCoordinator, item_id: str, key: str, name: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._item_id = item_id
        self._attr_name = name
        # unique_id is unchanged since 0.2.x; renaming it would create new entities.
        self._attr_unique_id = f"{entry.entry_id}_{self._kind}_{item_id}_{key}"
        item_name = self._attrs.get("name", item_id)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_{self._kind}_{item_id}")},
            name=f"{self._model} {item_name}",
            manufacturer=MANUFACTURER,
            model=self._model,
            sw_version=coordinator.version,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=(
                f"{entry.data[CONF_URL]}/{self._url_path}/{item_id}" if self._url_path else None
            ),
        )

    @property
    def _item(self) -> dict | None:
        return getattr(self.coordinator.data, self._kind).get(self._item_id)

    @property
    def _attrs(self) -> dict:
        item = self._item
        return item.get("attributes", {}) if item else {}

    @property
    def available(self) -> bool:
        return super().available and self._item is not None


# ---------- accounts ----------

class AccountBalanceSensor(FireflyItemSensor):
    _kind = "accounts"
    _model = "Account"
    _url_path = "accounts/show"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:bank"

    def __init__(self, coordinator: FireflyCoordinator, item_id: str) -> None:
        super().__init__(coordinator, item_id, "balance", "Balance")

    @property
    def native_value(self) -> float | None:
        return _num(self._attrs.get("current_balance"))

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self._attrs.get("currency_code")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        a = self._attrs
        return {
            "iban": a.get("iban"),
            "account_number": a.get("account_number"),
            "role": a.get("account_role"),
            "active": a.get("active"),
            "include_net_worth": a.get("include_net_worth"),
            "balance_date": a.get("current_balance_date"),
        }


class TotalBalanceSensor(CoordinatorEntity[FireflyCoordinator], SensorEntity):
    """Total of all active accounts that count towards net worth."""

    _attr_has_entity_name = True
    _attr_name = "Total balance"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:scale-balance"

    def __init__(self, coordinator: FireflyCoordinator) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_total_balance"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Firefly III",
            manufacturer=MANUFACTURER,
            sw_version=coordinator.version,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=entry.data[CONF_URL],
        )

    def _totals(self) -> tuple[dict[str, float], str | None]:
        totals: dict[str, float] = defaultdict(float)
        counts: Counter[str] = Counter()
        for acc in self.coordinator.data.accounts.values():
            a = acc.get("attributes", {})
            if not a.get("active", True) or not a.get("include_net_worth", True):
                continue
            if (value := _num(a.get("current_balance"))) is None:
                continue
            cur = a.get("currency_code") or "EUR"
            totals[cur] += value
            counts[cur] += 1
        main = counts.most_common(1)[0][0] if counts else None
        return totals, main

    @property
    def native_value(self) -> float | None:
        totals, main = self._totals()
        return round(totals[main], 2) if main else None

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self._totals()[1]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        totals, _ = self._totals()
        data = self.coordinator.data
        return {
            "per_currency": {k: round(v, 2) for k, v in totals.items()},
            "account_count": len(data.accounts),
            "period_start": data.period_start.isoformat(),
            "period_end": data.period_end.isoformat(),
        }


# ---------- piggy banks ----------

# (API field / key, name, monetary?, icon)
PIGGY_SENSORS = [
    ("current_amount", "Saved", True, "mdi:piggy-bank"),
    ("target_amount", "Target", True, "mdi:flag-checkered"),
    ("left_to_save", "Left to save", True, "mdi:cash-clock"),
    ("percentage", "Progress", False, "mdi:percent-circle"),
]


class PiggySensor(FireflyItemSensor):
    _kind = "piggy_banks"
    _model = "Piggy bank"
    _url_path = "piggy-banks/show"
    _attr_suggested_display_precision = 2

    def __init__(
        self, coordinator: FireflyCoordinator, item_id: str,
        field: str, name: str, monetary: bool, icon: str,
    ) -> None:
        super().__init__(coordinator, item_id, field, name)
        self._field = field
        self._monetary = monetary
        self._attr_icon = icon
        if monetary:
            self._attr_device_class = SensorDeviceClass.MONETARY
            self._attr_state_class = SensorStateClass.TOTAL
        else:
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_suggested_display_precision = 0

    @property
    def native_value(self) -> float | None:
        if self._field == "percentage":
            return _piggy_percentage(self._attrs)
        return _num(self._attrs.get(self._field))

    @property
    def native_unit_of_measurement(self) -> str | None:
        if self._monetary:
            return self._attrs.get("currency_code")
        return PERCENTAGE

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self._field != "current_amount":
            return None
        a = self._attrs
        # Firefly III 6.2+: several accounts per piggy bank; older: account_name
        accounts = [x.get("name") for x in a.get("accounts") or [] if x.get("name")]
        if not accounts and a.get("account_name"):
            accounts = [a["account_name"]]
        return {
            "target": _num(a.get("target_amount")),
            "progress": _piggy_percentage(a),
            "start_date": a.get("start_date"),
            "target_date": a.get("target_date"),
            "accounts": accounts,
            "group": a.get("object_group_title"),
            "active": a.get("active"),
            "notes": (a.get("notes") or "").strip() or None,
        }


# ---------- subscriptions ----------

class SubscriptionBase(FireflyItemSensor):
    _kind = "bills"
    _model = "Subscription"

    @property
    def _info(self) -> dict[str, Any]:
        item = self._item
        return _bill_info(item) if item else {}


class SubscriptionStatusSensor(SubscriptionBase):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = SUBSCRIPTION_STATES
    _attr_translation_key = "subscription_status"
    _attr_icon = "mdi:calendar-sync"

    def __init__(self, coordinator: FireflyCoordinator, item_id: str) -> None:
        super().__init__(coordinator, item_id, "status", "Status")

    @property
    def native_value(self) -> str | None:
        return self._info.get("status")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        a, info = self._attrs, self._info
        data = self.coordinator.data

        def iso(d: date | None) -> str | None:
            return d.isoformat() if d else None

        return {
            "expected_date": iso(info.get("expected")),
            "next_expected_date": iso(info.get("next_expected")),
            "paid_on": iso(info.get("paid_date")),
            "amount_paid": info.get("paid_amount"),
            "payments_this_month": info.get("paid_count"),
            "amount_min": _num(a.get("amount_min")),
            "amount_max": _num(a.get("amount_max")),
            "currency": a.get("currency_code"),
            "frequency": a.get("repeat_freq"),
            "group": a.get("object_group_title"),
            "period_start": data.period_start.isoformat(),
            "period_end": data.period_end.isoformat(),
        }


class SubscriptionDateSensor(SubscriptionBase):
    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, coordinator, item_id, field: str, name: str, icon: str) -> None:
        super().__init__(coordinator, item_id, field, name)
        self._field = field
        self._attr_icon = icon

    @property
    def native_value(self) -> date | None:
        return self._info.get(self._field)


class SubscriptionAmountSensor(SubscriptionBase):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:cash"

    def __init__(self, coordinator, item_id, field: str, name: str) -> None:
        super().__init__(coordinator, item_id, field, name)
        self._field = field

    @property
    def native_value(self) -> float | None:
        if self._field == "paid_amount":
            return self._info.get("paid_amount")
        lo, hi = _num(self._attrs.get("amount_min")), _num(self._attrs.get("amount_max"))
        if lo is None or hi is None:
            return lo if hi is None else hi
        return round((lo + hi) / 2, 2)

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self._attrs.get("currency_code")


MONTHS = [
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
]


class SubscriptionPaidTextSensor(SubscriptionBase):
    """Payment date or amount as readable text, with a text when nothing has been paid yet.

    The raw values (ISO date and number) are attributes of the Status sensor.
    """

    def __init__(self, coordinator, item_id, field: str, name: str, icon: str) -> None:
        super().__init__(coordinator, item_id, field, name)
        self._field = field
        self._attr_icon = icon

    @property
    def native_value(self) -> str | None:
        if self._item is None:
            return None
        value = self._info.get(self._field)
        if self._field == "paid_date":
            if value is None:
                return "Date unknown"
            return f"{value.day} {MONTHS[value.month - 1]} {value.year}"
        if value is None:
            return "Not paid yet"
        symbol = self._attrs.get("currency_symbol") or self._attrs.get("currency_code") or ""
        return f"{symbol} {value:,.2f}".strip()
