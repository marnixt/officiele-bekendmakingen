"""Sensors for Officiële Bekendmakingen."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import BekendmakingenConfigEntry, BekendmakingenCoordinator, NearbyBekendmaking
from .entity import BekendmakingenEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BekendmakingenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [NearbyCountSensor(coordinator), NextReactionDeadlineSensor(coordinator)]
    )


class NearbyCountSensor(BekendmakingenEntity, SensorEntity):
    """Number of publications within the radius; the closest ones as attributes."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator: BekendmakingenCoordinator) -> None:
        super().__init__(coordinator, "nearby")

    @property
    def native_value(self) -> int:
        return len(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"items": self.coordinator.items_as_dicts(self.coordinator.data)}


class NextReactionDeadlineSensor(BekendmakingenEntity, SensorEntity):
    """The first upcoming end of a reaction period within the radius."""

    _attr_device_class = SensorDeviceClass.DATE
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator: BekendmakingenCoordinator) -> None:
        super().__init__(coordinator, "next_reaction_deadline")

    def _open(self) -> list[NearbyBekendmaking]:
        today = dt_util.now().date()
        return sorted(
            (
                n
                for n in self.coordinator.data
                if n.item.reaction_deadline and n.item.reaction_deadline >= today
            ),
            key=lambda n: n.item.reaction_deadline,
        )

    @property
    def native_value(self) -> date | None:
        open_items = self._open()
        return open_items[0].item.reaction_deadline if open_items else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"items": self.coordinator.items_as_dicts(self._open())}
