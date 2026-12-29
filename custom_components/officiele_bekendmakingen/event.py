"""Event entity for Officiële Bekendmakingen."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import EVENT_NEW_PUBLICATION, EVENT_TYPE_NEW_PUBLICATION
from .coordinator import BekendmakingenConfigEntry, BekendmakingenCoordinator
from .entity import BekendmakingenEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BekendmakingenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([NewPublicationEvent(entry.runtime_data)])


class NewPublicationEvent(BekendmakingenEntity, EventEntity):
    """The latest publication that newly appeared within the radius."""

    _attr_event_types = [EVENT_TYPE_NEW_PUBLICATION]

    def __init__(self, coordinator: BekendmakingenCoordinator) -> None:
        super().__init__(coordinator, "new_publication")

    @property
    def available(self) -> bool:
        """Stay available when an update fails.

        The last event is still true then, and coming back from unavailable would look like
        a new event to automations with a state trigger.
        """
        return True

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            self.hass.bus.async_listen(EVENT_NEW_PUBLICATION, self._async_new_publication)
        )

    @callback
    def _async_new_publication(self, event: Event) -> None:
        """Take over a publication announced for this zone."""
        if event.data.get("entry_id") != self.coordinator.config_entry.entry_id:
            return
        attributes = {key: value for key, value in event.data.items() if key != "entry_id"}
        self._trigger_event(EVENT_TYPE_NEW_PUBLICATION, attributes)
        self.async_write_ha_state()
