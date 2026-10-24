from uuid import uuid4

import pytest
from textual.widgets import Button

from what_to_do.tasks.models import ResourceType, Task
from what_to_do.tui.app import WhatToDoApp
from what_to_do.tui.messages import CreateResource, CreationCancelled, ResourceSaved
from what_to_do.tui.widgets.resource_details import (
    RESOURCE_VIEWS,
    NoResourceSelectedView,
    ResourceDetailsPanel,
    TaskView,
)


@pytest.mark.asyncio
async def test_start_in_read_mode(tui_app: WhatToDoApp) -> None:
    """Test visibility of action buttons"""
    async with tui_app.run_test() as _:
        panel = tui_app.query_one(ResourceDetailsPanel)

        assert panel.query_one("#edit", Button).display
        assert panel.query_one("#delete", Button).display
        assert not panel.query_one("#save", Button).display
        assert not panel.query_one("#cancel", Button).display


@pytest.mark.asyncio
async def test_toggle_to_edit_mode(tui_app: WhatToDoApp) -> None:
    """Test visibility of action buttons"""
    async with tui_app.run_test() as _:
        panel = tui_app.query_one(ResourceDetailsPanel)
        panel.toggle_mode()

        assert not panel.query_one("#edit", Button).display
        assert not panel.query_one("#delete", Button).display
        assert panel.query_one("#save", Button).display
        assert panel.query_one("#cancel", Button).display


@pytest.mark.asyncio
async def test_set_resource_replaces_current_view(
    tui_app: WhatToDoApp,
    persisted_task: Task,
    another_persisted_task: Task,
) -> None:
    """Make sure views overwrite upon selecting a new resource"""
    async with tui_app.run_test() as pilot:
        # setup
        panel = tui_app.query_one(ResourceDetailsPanel)

        # check initial view
        await panel.set_resource(ResourceType.TASKS, persisted_task.id)
        await pilot.pause()
        first_view = panel.query_one(TaskView)
        assert first_view.resource_id == persisted_task.id

        # change selection
        await panel.set_resource(ResourceType.TASKS, another_persisted_task.id)
        await pilot.pause()

        # now should still be just one view available
        views = panel.query(TaskView)
        assert len(views) == 1
        assert views.first().resource_id == another_persisted_task.id


@pytest.mark.asyncio
async def test_toggle_mode_reaches_resource_view(
    tui_app: WhatToDoApp, persisted_task: Task
) -> None:
    """A call to .toggle_mode() should effect the underlying view"""
    async with tui_app.run_test() as pilot:
        # setup
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.TASKS, persisted_task.id)
        await pilot.pause()

        # initially in read mode
        view = panel.query_one(TaskView)
        assert not view.editing_enabled

        # toggle to editing mode
        panel.toggle_mode()
        assert view.editing_enabled


@pytest.mark.asyncio
async def test_resource_saved_returns_panel_to_read_mode(
    tui_app: WhatToDoApp, persisted_task: Task
) -> None:
    """Turn off edit mode after saving."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.TASKS, persisted_task.id)
        await pilot.pause()

        panel.set_editing_mode(True)
        panel.post_message(ResourceSaved(ResourceType.TASKS, persisted_task.id))
        await pilot.pause()
        assert panel.editing_enabled is False


@pytest.mark.asyncio
@pytest.mark.parametrize("resource_type", [t for t in ResourceType])
async def test_create_resource_message_opens_correct_view(
    tui_app: WhatToDoApp, resource_type: ResourceType
) -> None:
    """Creating a new task should open a new view of the appropriate type in edit mode."""
    async with tui_app.run_test() as pilot:
        new_id = uuid4()
        panel = tui_app.query_one(ResourceDetailsPanel)
        panel.post_message(CreateResource(resource_type, new_id))
        await pilot.pause()
        assert isinstance(panel.resource_view, RESOURCE_VIEWS[resource_type])
        assert panel.editing_enabled is True


@pytest.mark.asyncio
async def test_creation_cancelled_sets_empty_view(tui_app: WhatToDoApp) -> None:
    """Cancelling creation of resource should return to empty / no-op view"""
    async with tui_app.run_test() as pilot:
        new_id = uuid4()
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.TASKS, new_id)
        await pilot.pause()

        panel.post_message(CreationCancelled())
        await pilot.pause()
        assert isinstance(panel.resource_view, NoResourceSelectedView)
