from uuid import uuid4

import pytest
from textual.widgets import Input

from tests.integration.tui.helpers import capture_messages
from what_to_do.tasks.models import Group, ResourceType
from what_to_do.tui.app import ResourceDetailsPanel, WhatToDoApp
from what_to_do.tui.messages import CreationCancelled, ResourceDeleted, ResourceSaved
from what_to_do.tui.widgets.group_view import GroupView


@pytest.mark.asyncio
async def test_group_view_starts_in_read_mode(
    tui_app: WhatToDoApp, persisted_group: Group
) -> None:
    """resource view should start in read-only mode."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.GROUPS, persisted_group.id)
        await pilot.pause()

        view = panel.query_one(GroupView)
        name = view.query_one("#group-name", Input)
        assert name.value == persisted_group.name
        assert name.disabled


@pytest.mark.asyncio
async def test_toggle_mode_enables_editing(
    tui_app: WhatToDoApp, persisted_group: Group
) -> None:
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.GROUPS, persisted_group.id)
        await pilot.pause()

        view = panel.query_one(GroupView)
        panel.toggle_mode()
        await pilot.pause()

        assert view.editing_enabled
        assert not view.query_one("#group-name", Input).disabled


@pytest.mark.asyncio
async def test_save_existing_Group_posts_message(
    tui_app: WhatToDoApp, persisted_group: Group
) -> None:
    """Saving should emit a signal / post message."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.GROUPS, persisted_group.id)
        await pilot.pause()

        view = panel.query_one(GroupView)
        title_input = view.query_one("#group-name", Input)
        title_input.value = "Updated Group name"

        with capture_messages(view) as messages:
            view.save()
            await pilot.pause()

        assert any(isinstance(m, ResourceSaved) for m in messages)


@pytest.mark.asyncio
async def test_no_save_message_without_name(
    tui_app: WhatToDoApp, persisted_group: Group
) -> None:
    """Cannot save if required fields are missing a value."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.GROUPS, persisted_group.id)
        await pilot.pause()

        # set an empty name
        view = panel.query_one(GroupView)
        view.query_one("#group-name", Input).value = ""

        # make sure no ResourceSaved message is sent when attempting to save
        with capture_messages(view) as messages:
            view.save()
            await pilot.pause()
        assert not any(isinstance(m, ResourceSaved) for m in messages)


@pytest.mark.asyncio
async def test_cancel_creation_posts_message(tui_app: WhatToDoApp) -> None:
    """Cancelling the creation of a new resource should emit message."""
    async with tui_app.run_test() as pilot:
        new_id = uuid4()
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.GROUPS, new_id)
        await pilot.pause()

        view = panel.query_one(GroupView)
        with capture_messages(view) as messages:
            view.cancel()
            await pilot.pause()
        assert any(isinstance(m, CreationCancelled) for m in messages)


@pytest.mark.asyncio
async def test_delete_posts_message(
    tui_app: WhatToDoApp, persisted_group: Group
) -> None:
    """Deleting should emit a signal / post message."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.GROUPS, persisted_group.id)
        await pilot.pause()

        view = panel.query_one(GroupView)
        with capture_messages(view) as messages:
            view.delete()
            await pilot.pause()
        assert any(isinstance(m, ResourceDeleted) for m in messages)
