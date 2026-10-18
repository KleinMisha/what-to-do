import pytest
from textual.widgets import Button

from what_to_do.tasks.models import ResourceType, Task
from what_to_do.tui.app import WhatToDoApp
from what_to_do.tui.widgets.resource_details import ResourceDetailsPanel, TaskView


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
