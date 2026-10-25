from collections.abc import Callable
from typing import cast

import pytest
from textual.widgets import Button, Select

from what_to_do.tasks.models import ResourceType
from what_to_do.tui.app import WhatToDoApp
from what_to_do.tui.widgets.new_resource_modal import ModalResult, NewResourceModal


@pytest.fixture
def on_modal_dismissed() -> tuple[
    dict[str, ModalResult], Callable[[ModalResult], None]
]:
    """mock the callback"""
    result: dict[str, ModalResult] = {"value": None}

    def callback(value: ModalResult) -> None:
        result["value"] = value

    return result, callback


@pytest.mark.asyncio
@pytest.mark.parametrize("resource_type", [t for t in ResourceType])
async def test_resource_type_sends_when_ok_pressed(
    tui_app: WhatToDoApp,
    resource_type: ResourceType,
    on_modal_dismissed: tuple[dict[str, ModalResult], Callable[[ModalResult], None]],
) -> None:
    """Confirming your selection should close the modal and send the selection along with the ScreenResult"""

    result, callback = on_modal_dismissed
    async with tui_app.run_test() as pilot:
        # open the modal and bind the callback
        tui_app.push_screen(NewResourceModal(), callback)
        await pilot.pause()
        modal = tui_app.screen
        assert isinstance(modal, NewResourceModal)

        # select the resource type
        selection = cast(
            Select[ModalResult], modal.query_one("#resource-type", Select)
        ).value = resource_type

        # trigger confirmation
        await pilot.click("#OK")
        await pilot.pause()

        assert result["value"] == selection


@pytest.mark.asyncio
@pytest.mark.parametrize("resource_type", [t for t in ResourceType])
async def test_resource_type_sends_when_key_binding_pressed(
    tui_app: WhatToDoApp,
    resource_type: ResourceType,
    on_modal_dismissed: tuple[dict[str, ModalResult], Callable[[ModalResult], None]],
) -> None:
    """Confirming your selection should close the modal and send the selection along with the ScreenResult"""

    result, callback = on_modal_dismissed
    async with tui_app.run_test() as pilot:
        # open the modal and bind the callback
        tui_app.push_screen(NewResourceModal(), callback)
        await pilot.pause()
        modal = tui_app.screen
        assert isinstance(modal, NewResourceModal)

        # select the resource type
        selection = cast(
            Select[ModalResult], modal.query_one("#resource-type", Select)
        ).value = resource_type

        # trigger confirmation
        await pilot.press("cmd+enter")
        await pilot.pause()

        assert result["value"] == selection


@pytest.mark.asyncio
async def test_cancellation_sends_none_when_button_pressed(
    tui_app: WhatToDoApp,
    on_modal_dismissed: tuple[dict[str, ModalResult], Callable[[ModalResult], None]],
) -> None:
    """Canceling action should close modal and not send any signal/data (None)"""
    result, callback = on_modal_dismissed
    async with tui_app.run_test() as pilot:
        # open the modal and bind the callback
        tui_app.push_screen(NewResourceModal(), callback)
        await pilot.pause()
        modal = tui_app.screen
        assert isinstance(modal, NewResourceModal)

        # trigger cancellation
        await pilot.click("#cancel")
        await pilot.pause()

        assert result["value"] is None


@pytest.mark.asyncio
async def test_cancellation_sends_none_when_key_binding_pressed(
    tui_app: WhatToDoApp,
    on_modal_dismissed: tuple[dict[str, ModalResult], Callable[[ModalResult], None]],
) -> None:
    """Canceling action should close modal and not send any signal/data (None)"""
    result, callback = on_modal_dismissed
    async with tui_app.run_test() as pilot:
        # open the modal and bind the callback
        tui_app.push_screen(NewResourceModal(), callback)
        await pilot.pause()
        modal = tui_app.screen
        assert isinstance(modal, NewResourceModal)

        # trigger cancellation
        await pilot.press("c")
        await pilot.pause()

        assert result["value"] is None
