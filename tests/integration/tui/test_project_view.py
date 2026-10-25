from typing import cast
from uuid import UUID, uuid4

import pytest
from textual.widgets import Input, Select, TextArea

from tests.integration.tui.helpers import capture_messages
from what_to_do.tasks.models import Project, ResourceType
from what_to_do.tui.app import ResourceDetailsPanel, WhatToDoApp
from what_to_do.tui.messages import CreationCancelled, ResourceDeleted, ResourceSaved
from what_to_do.tui.widgets.project_view import ProjectView


@pytest.mark.asyncio
async def test_project_view_starts_in_read_mode(
    tui_app: WhatToDoApp, persisted_project: Project
) -> None:
    """resource view should start in read-only mode."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.PROJECTS, persisted_project.id)
        await pilot.pause()

        view = panel.query_one(ProjectView)
        name = view.query_one("#project-name", Input)
        description = view.query_one("#project-description", TextArea)
        group = cast(Select[UUID], view.query_one("#project-group-field", Select))

        assert name.value == persisted_project.name
        assert description.text == (persisted_project.description or "")
        assert group.value == persisted_project.group_id

        assert name.disabled
        assert description.read_only
        assert group.disabled


@pytest.mark.asyncio
async def test_toggle_mode_enables_editing(
    tui_app: WhatToDoApp, persisted_project: Project
) -> None:
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.PROJECTS, persisted_project.id)
        await pilot.pause()

        view = panel.query_one(ProjectView)
        panel.toggle_mode()
        await pilot.pause()

        assert view.editing_enabled
        assert not view.query_one("#project-name", Input).disabled
        assert not view.query_one("#project-description", TextArea).read_only


@pytest.mark.asyncio
async def test_save_existing_project_posts_message(
    tui_app: WhatToDoApp, persisted_project: Project
) -> None:
    """Saving should emit a signal / post message."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.PROJECTS, persisted_project.id)
        await pilot.pause()

        view = panel.query_one(ProjectView)
        title_input = view.query_one("#project-name", Input)
        title_input.value = "Updated project name"

        with capture_messages(view) as messages:
            view.save()
            await pilot.pause()

        assert any(isinstance(m, ResourceSaved) for m in messages)


@pytest.mark.asyncio
async def test_no_save_message_without_name(
    tui_app: WhatToDoApp, persisted_project: Project
) -> None:
    """Cannot save if required fields are missing a value."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.PROJECTS, persisted_project.id)
        await pilot.pause()

        # set an empty name
        view = panel.query_one(ProjectView)
        view.query_one("#project-name", Input).value = ""

        # make sure no ResourceSaved message is sent when attempting to save
        with capture_messages(view) as messages:
            view.save()
            await pilot.pause()
        assert not any(isinstance(m, ResourceSaved) for m in messages)


@pytest.mark.asyncio
async def test_no_save_message_without_group_id(
    tui_app: WhatToDoApp, persisted_project: Project
) -> None:
    """Cannot save if required fields are missing a value."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.PROJECTS, persisted_project.id)
        await pilot.pause()

        # unset group id
        view = panel.query_one(ProjectView)
        view.query_one("#project-group-field", Select).clear()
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
        await panel.set_resource(ResourceType.PROJECTS, new_id)
        await pilot.pause()

        view = panel.query_one(ProjectView)
        with capture_messages(view) as messages:
            view.cancel()
            await pilot.pause()
        assert any(isinstance(m, CreationCancelled) for m in messages)


@pytest.mark.asyncio
async def test_delete_posts_message(
    tui_app: WhatToDoApp, persisted_project: Project
) -> None:
    """Deleting should emit a signal / post message."""
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceDetailsPanel)
        await panel.set_resource(ResourceType.PROJECTS, persisted_project.id)
        await pilot.pause()

        view = panel.query_one(ProjectView)
        with capture_messages(view) as messages:
            view.delete()
            await pilot.pause()
        assert any(isinstance(m, ResourceDeleted) for m in messages)
