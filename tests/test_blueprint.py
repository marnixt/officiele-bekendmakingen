"""Tests for the notification blueprint."""

from pathlib import Path

import pytest
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint
from homeassistant.util.yaml import load_yaml_dict

from custom_components.officiele_bekendmakingen.const import EVENT_NEW_PUBLICATION

ROOT = Path(__file__).parent.parent
BLUEPRINTS = sorted((ROOT / "blueprints").rglob("*.yaml"))


@pytest.mark.parametrize("path", BLUEPRINTS, ids=lambda p: p.stem)
def test_blueprint_is_valid(path):
    blueprint = Blueprint(
        load_yaml_dict(path),
        expected_domain="automation",
        path=path.name,
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
    )
    assert blueprint.validate() is None
    # Re-importing uses this address, so it has to point at the file itself.
    assert blueprint.metadata["source_url"].endswith(
        f"/blob/main/{path.relative_to(ROOT).as_posix()}"
    )
    assert blueprint.data["triggers"][0]["event_type"] == EVENT_NEW_PUBLICATION


def test_blueprints_found():
    assert BLUEPRINTS
