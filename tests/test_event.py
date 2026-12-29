"""Tests for the event entity and when publications are announced."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.core import Event

from custom_components.officiele_bekendmakingen.api import Bekendmaking
from custom_components.officiele_bekendmakingen.const import EVENT_NEW_PUBLICATION
from custom_components.officiele_bekendmakingen.coordinator import (
    BekendmakingenCoordinator,
    NearbyBekendmaking,
)
from custom_components.officiele_bekendmakingen.event import NewPublicationEvent


def _entity() -> NewPublicationEvent:
    coordinator = MagicMock()
    coordinator.config_entry.entry_id = "entry"
    entity = NewPublicationEvent(coordinator)
    entity.async_write_ha_state = MagicMock()
    return entity


def _event(entry_id: str) -> Event:
    return Event(
        EVENT_NEW_PUBLICATION,
        {"entry_id": entry_id, "zone": "zone.home", "identifier": "gmb-1", "title": "Titel"},
    )


def test_event_entity_takes_over_announcement():
    entity = _entity()
    assert entity.unique_id == "entry_new_publication"
    assert entity.state is None

    entity._async_new_publication(_event("entry"))
    assert entity.state is not None
    assert entity.state_attributes == {
        "event_type": "new_publication",
        "zone": "zone.home",
        "identifier": "gmb-1",
        "title": "Titel",
    }
    entity.async_write_ha_state.assert_called_once()


def test_event_entity_ignores_other_zones():
    entity = _entity()
    entity._async_new_publication(_event("another"))
    assert entity.state is None
    entity.async_write_ha_state.assert_not_called()


def test_event_entity_stays_available_when_an_update_fails():
    entity = _entity()
    entity.coordinator.last_update_success = False
    assert entity.available


def _coordinator(pending: list[NearbyBekendmaking]) -> BekendmakingenCoordinator:
    coordinator = BekendmakingenCoordinator.__new__(BekendmakingenCoordinator)
    coordinator.hass = MagicMock()
    coordinator.config_entry = MagicMock(options={}, data={"zone": "zone.home"}, entry_id="entry")
    coordinator._summaries = {}
    coordinator._pending = pending
    coordinator._latest = list(pending)
    coordinator._seen = {}
    coordinator._follows = []
    coordinator._worker = None
    coordinator._announcing = False
    return coordinator


def _nearby(identifier: str) -> NearbyBekendmaking:
    item = Bekendmaking(identifier, identifier, None, None, None, None, None, None)
    return NearbyBekendmaking(item, 10.0, (51.5, 5.0))


def test_worker_waits_until_the_entities_exist():
    coordinator = _coordinator([])
    coordinator._async_work = MagicMock()
    coordinator._start_worker()
    coordinator.config_entry.async_create_background_task.assert_not_called()

    coordinator.async_start_announcing()
    coordinator.config_entry.async_create_background_task.assert_called_once()


@pytest.mark.asyncio
async def test_announcements_are_spread_in_time():
    coordinator = _coordinator([_nearby("gmb-1"), _nearby("gmb-2"), _nearby("gmb-3")])
    with patch(
        "custom_components.officiele_bekendmakingen.coordinator.asyncio.sleep", AsyncMock()
    ) as sleep:
        await coordinator._async_work()
    assert coordinator.hass.bus.async_fire.call_count == 3
    # Only between announcements, not after the last one.
    assert sleep.await_count == 2
