from dataclasses import replace
from typing import cast
from uuid import UUID

import pytest
from textual.widgets import Button, Input, Select, TextArea

from what_to_do.client.task_clients import TaskClient
from what_to_do.tasks.models import Priority, ResourceType, Task
from what_to_do.tui.app import ResourceDetailsPanel, WhatToDoApp
from what_to_do.tui.helpers import get_tui_client
from what_to_do.tui.widgets.task_view import TaskView


@pytest.mark.asyncio
async def test_task_view_starts_in_read_mode(
    tui_app: WhatToDoApp,
    persisted_task: Task,
) -> None:
    async with tui_app.run_test() as pilot:
        await pilot.pause()
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.TASKS, persisted_task.id)

        view = panel.query_one(TaskView)
        title = view.query_one("#task-title", Input)
        description = view.query_one("#task-description", TextArea)
        group = cast(Select[UUID], view.query_one("#task-group-field", Select))
        project = cast(Select[UUID], view.query_one("#task-project-field", Select))
        priority = cast(
            Select[Priority], view.query_one("#task-priority-field", Select)
        )

        assert title.value == persisted_task.title
        assert description.text == (persisted_task.description or "")
        assert group.value == persisted_task.group_id

        assert title.disabled
        assert description.read_only
        assert group.disabled
        assert project.disabled
        assert priority.disabled

        assert view.query_one("#edit", Button).display
        assert not view.query_one("#save", Button).display
        assert not view.query_one("#cancel", Button).display


@pytest.mark.asyncio
async def test_toggle_mode_enables_editing(
    tui_app: WhatToDoApp,
    persisted_task: Task,
) -> None:
    async with tui_app.run_test() as pilot:
        await pilot.pause()

        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.TASKS, persisted_task.id)

        view = panel.query_one(TaskView)
        view.toggle_mode()
        await pilot.pause()

        assert view.editing_enabled
        assert not view.query_one("#task-title", Input).disabled
        assert not view.query_one("#task-description", TextArea).read_only
        assert view.query_one("#save", Button).display
        assert view.query_one("#cancel", Button).display


@pytest.mark.asyncio
async def test_clearing_group_clears_project_dropdown(
    tui_app: WhatToDoApp, persisted_project_task: Task
) -> None:

    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.TASKS, persisted_project_task.id)
        await pilot.pause()

        view = panel.query_one(TaskView)
        group_dropdown = cast(Select[UUID], view.query_one("#task-group-field", Select))
        project_dropdown = cast(
            Select[UUID], view.query_one("#task-project-field", Select)
        )

        # initially the project dropdown shows the group's projects
        assert group_dropdown.value == persisted_project_task.group_id
        assert project_dropdown.value == persisted_project_task.project_id
        # assert any(
        #     value == persisted_project_task.project_id
        #     for _, value in project_dropdown._options  # type: ignore
        # )

        # clear group selection
        group_dropdown.clear()
        await pilot.pause()

        # now projects should be cleared as well
        assert group_dropdown.value is Select.NULL
        assert project_dropdown.value is Select.NULL
        assert project_dropdown.disabled


@pytest.mark.asyncio
async def test_populate_details_without_priority(
    tui_app: WhatToDoApp,
    persisted_task: Task,
) -> None:
    assert persisted_task.priority is None

    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.TASKS, persisted_task.id)
        await pilot.pause()

        view = panel.query_one(TaskView)
        priority_dropdown = cast(
            Select[UUID], view.query_one("#task-priority-field", Select)
        )

        assert priority_dropdown.value is Select.NULL


@pytest.mark.asyncio
async def test_populate_details_with_priority(
    tui_app: WhatToDoApp,
    persisted_task: Task,
) -> None:
    task_with_priority = replace(
        persisted_task,
        priority=next(iter(Priority)),
    )

    # Persist the updated task using your existing client fixture/client API.
    with get_tui_client(ResourceType.TASKS) as client:
        assert isinstance(client, TaskClient)
        client.update(
            task_with_priority.id,
            title=task_with_priority.title,
            group_id=task_with_priority.group_id,
            priority=task_with_priority.priority,
        )

    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.TASKS, task_with_priority.id)
        await pilot.pause()

        view = panel.query_one(TaskView)
        priority_dropdown = cast(
            Select[UUID], view.query_one("#task-priority-field", Select)
        )
        assert priority_dropdown.value == task_with_priority.priority
