from typing import cast
from unittest.mock import patch
from uuid import UUID

import pytest
from textual.pilot import Pilot
from textual.widget import Widget
from textual.widgets import Button, Input, Select
from textual.widgets.tree import TreeNode

from tests.integration.tui.helpers import (
    find_tree_node,
    read_tree_nodes,
)
from what_to_do.core.exceptions import ResourceNotFoundError
from what_to_do.tasks.models import Group, Project, ResourceType, Task
from what_to_do.tui.app import (
    ApplicationState,
    ModalResult,
    NewResourceModal,
    WhatToDoApp,
)
from what_to_do.tui.helpers import get_tui_client
from what_to_do.tui.widgets.group_view import GroupView
from what_to_do.tui.widgets.no_op_view import NoResourceSelectedView
from what_to_do.tui.widgets.project_view import ProjectView
from what_to_do.tui.widgets.resource_details import (
    ResourceDetailsPanel,
    ResourceView,
)
from what_to_do.tui.widgets.resource_tree import ResourceTreePanel
from what_to_do.tui.widgets.task_view import TaskView

# Avoids typing this out many times below
TEST_CASES: list[tuple[ResourceType, str, type[Widget]]] = [
    (ResourceType.GROUPS, "persisted_group", GroupView),
    (ResourceType.PROJECTS, "persisted_project", ProjectView),
    (ResourceType.TASKS, "persisted_task", TaskView),
]

# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("resource_type", "resource_fixture", "expected_view"),
    TEST_CASES,
)
async def test_tree_selection_updates_details_panel(
    tui_app: WhatToDoApp,
    request: pytest.FixtureRequest,
    resource_type: ResourceType,
    resource_fixture: str,
    expected_view: type[ResourceView],
) -> None:
    """navigating through tree panel should affect the view in the details panel."""
    resource: Task | Project | Group = request.getfixturevalue(resource_fixture)

    async with tui_app.run_test() as pilot:
        # make selection in tree view
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree
        node = find_tree_node(tree.root, resource_type, resource.id)
        tree.select_node(node)
        await pilot.pause()

        # check that correct view is displayed in details panel
        details_panel = tui_app.query_one(ResourceDetailsPanel)
        assert isinstance(details_panel.resource_view, expected_view)


@pytest.mark.asyncio
async def test_selecting_different_resource_replaces_details_view(
    tui_app: WhatToDoApp, persisted_group: Group, persisted_project: Project
) -> None:
    """Selecting another tree node should update the details panel."""

    async with tui_app.run_test() as pilot:
        tree_panel = tui_app.query_one(ResourceTreePanel)
        details_panel = tui_app.query_one(ResourceDetailsPanel)
        tree = tree_panel.resource_tree

        # select first node (a group)
        group_node = find_tree_node(tree.root, ResourceType.GROUPS, persisted_group.id)
        tree.select_node(group_node)
        await pilot.pause()
        first_view = details_panel.resource_view
        assert isinstance(details_panel.resource_view, GroupView)

        # select second node (a project)
        project_node = find_tree_node(
            tree.root, ResourceType.PROJECTS, persisted_project.id
        )
        tree.select_node(project_node)
        await pilot.pause()
        assert isinstance(details_panel.resource_view, ProjectView)
        assert details_panel.resource_view is not first_view


# ---------------------------------------------------------------------------
# Resource creation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(("resource_type", "resource_fixture", "view_type"), TEST_CASES)
async def test_create_new_resource(
    tui_app: WhatToDoApp,
    request: pytest.FixtureRequest,
    resource_type: ResourceType,
    resource_fixture: str,
    view_type: type[Widget],
) -> None:
    """Create a resource, then save it, assert affects on both details panel and tree panel."""
    resource: Task | Project | Group = request.getfixturevalue(resource_fixture)

    async with tui_app.run_test() as pilot:
        # start creating new resource
        await pilot.press("n")
        await pilot.pause()

        # make selection for resource type to create in modal
        modal = tui_app.screen
        assert isinstance(modal, NewResourceModal)
        dropdown = cast(Select[ModalResult], modal.query_one("#resource-type", Select))
        dropdown.value = resource_type
        await pilot.click("#OK")
        await pilot.pause()
        details_panel = tui_app.query_one(ResourceDetailsPanel)

        # should be expected view in editing mode
        assert isinstance(details_panel.resource_view, view_type)
        assert details_panel.editing_enabled

        # back in main screen
        view = details_panel.query_one(view_type)

        # populate the required fields:
        match resource_type:
            case ResourceType.GROUPS:
                view.query_one("#group-name", Input).value = "Integration test group"

            case ResourceType.PROJECTS:
                view.query_one(
                    "#project-name", Input
                ).value = "Integration test project"
                dropdown = cast(
                    Select[UUID], view.query_one("#project-group-field", Select)
                )
                dropdown.value = cast(Project, resource).group_id
            case ResourceType.TASKS:
                view.query_one("#task-title", Input).value = "Integration test task"
                dropdown = cast(
                    Select[UUID], view.query_one("#task-group-field", Select)
                )
                dropdown.value = cast(Task, resource).group_id

        await pilot.pause()

        # save edits
        details_panel.query_one("#save", Button).press()
        await pilot.pause()

        # details panel should show the expected view in read-only mode
        assert isinstance(details_panel.resource_view, view_type)
        assert not details_panel.editing_enabled

        # tree panel should show the new node
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree
        node = find_tree_node(tree.root, resource_type, resource.id)
        assert node is not None


@pytest.mark.asyncio
@pytest.mark.parametrize(("resource_type", "resource_fixture", "view_type"), TEST_CASES)
async def test_cancel_resource_creation(
    tui_app: WhatToDoApp,
    resource_type: ResourceType,
    resource_fixture: str,
    view_type: type[Widget],
) -> None:
    """Start creating a resource, then cancel before saving, assert affects on both details panel and tree panel."""

    async with tui_app.run_test() as pilot:
        # check the available nodes in the tree view before starting creation
        tree_panel = tui_app.query_one(ResourceTreePanel)
        await pilot.pause()
        initial_nodes = read_tree_nodes(tree_panel.resource_tree)

        # start creating new resource
        await pilot.press("n")
        await pilot.pause()

        # make selection for resource type to create in modal
        modal = tui_app.screen
        assert isinstance(modal, NewResourceModal)
        dropdown = cast(Select[ModalResult], modal.query_one("#resource-type", Select))
        dropdown.value = resource_type
        await pilot.click("#OK")
        await pilot.pause()
        details_panel = tui_app.query_one(ResourceDetailsPanel)

        # should be expected view in editing mode
        assert isinstance(details_panel.resource_view, view_type)
        assert details_panel.editing_enabled

        # cancel editing
        await pilot.click("#cancel")
        await pilot.pause()

        # assert details panel no longer shows that resource and we switched back to read mode
        assert not isinstance(details_panel.resource_view, view_type)
        assert not details_panel.editing_enabled

        # assert that new node does not appear in the tree
        current_nodes = read_tree_nodes(tree_panel.resource_tree)
        assert current_nodes == initial_nodes


@pytest.mark.asyncio
async def test_cancel_create_resource_modal(
    tui_app: WhatToDoApp,
) -> None:
    """Cancelling the creation modal should not create or select a resource."""
    async with tui_app.run_test() as pilot:
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree
        details_panel = tui_app.query_one(ResourceDetailsPanel)

        initial_nodes = read_tree_nodes(tree)
        initial_view = details_panel.resource_view
        initial_editing_enabled = details_panel.editing_enabled

        # Open the creation modal.
        await pilot.press("n")
        await pilot.pause()

        assert isinstance(tui_app.screen, NewResourceModal)

        # Cancel the modal.
        await pilot.click("#cancel")
        await pilot.pause()

        # The modal should close without changing the current selection.
        assert not isinstance(tui_app.screen, NewResourceModal)
        assert details_panel.resource_view is initial_view
        assert details_panel.editing_enabled == initial_editing_enabled

        # The tree should remain unchanged.
        assert read_tree_nodes(tree) == initial_nodes


# ---------------------------------------------------------------------------
# Resource editing
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
@pytest.mark.parametrize(("resource_type", "resource_fixture", "view_type"), TEST_CASES)
async def test_edit_resource(
    tui_app: WhatToDoApp,
    request: pytest.FixtureRequest,
    resource_type: ResourceType,
    resource_fixture: str,
    view_type: type[Widget],
) -> None:
    """Edit an existing resource and save changes"""
    resource: Task | Project | Group = request.getfixturevalue(resource_fixture)
    widget_id: dict[ResourceType, str] = {
        ResourceType.TASKS: "#task-title",
        ResourceType.PROJECTS: "#project-name",
        ResourceType.GROUPS: "#group-name",
    }
    async with tui_app.run_test() as pilot:
        # select the resource from the tree
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree
        node = find_tree_node(tree.root, resource_type, resource.id)
        assert node is not None
        tree_panel.resource_tree.select_node(node)
        await pilot.pause()

        # edit
        await pilot.click("#edit")
        await pilot.pause()
        details_panel = tui_app.query_one(ResourceDetailsPanel)
        view = cast(Widget, details_panel.resource_view)
        field = view.query_one(widget_id[resource_type], Input)
        field.value = "after the update"
        assert field.value == "after the update"

        # save changes
        await pilot.click("#save")
        await pilot.pause()

        # details panel should keep same view and turn off editing
        assert details_panel.resource_view is view
        assert not details_panel.editing_enabled

        # displayed value should reflect change
        assert field.value == "after the update"

        # the new data persists
        with get_tui_client(resource_type) as client:
            updated_resource = client.get(resource.id)

            assert updated_resource is not None

            if resource_type is ResourceType.TASKS:
                assert isinstance(updated_resource, Task)
                assert updated_resource.title == "after the update"
            else:
                assert isinstance(updated_resource, Group | Project)
                assert updated_resource.name == "after the update"


@pytest.mark.asyncio
@pytest.mark.parametrize(("resource_type", "resource_fixture", "view_type"), TEST_CASES)
async def test_cancel_editing(
    tui_app: WhatToDoApp,
    request: pytest.FixtureRequest,
    resource_type: ResourceType,
    resource_fixture: str,
    view_type: type[Widget],
) -> None:
    """Cancel editing an existing resource and restore its original values."""
    resource: Task | Project | Group = request.getfixturevalue(resource_fixture)
    widget_id: dict[ResourceType, str] = {
        ResourceType.TASKS: "#task-title",
        ResourceType.PROJECTS: "#project-name",
        ResourceType.GROUPS: "#group-name",
    }
    async with tui_app.run_test() as pilot:
        # select the resource from the tree
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree
        node = find_tree_node(tree.root, resource_type, resource.id)
        assert node is not None
        tree_panel.resource_tree.select_node(node)
        await pilot.pause()

        # store original value
        details_panel = tui_app.query_one(ResourceDetailsPanel)
        view = cast(Widget, details_panel.resource_view)
        field = view.query_one(widget_id[resource_type], Input)
        original_value = field.value

        # edit
        await pilot.click("#edit")
        await pilot.pause()
        field.value = "after the update"
        assert field.value == "after the update"

        # Cancel editing
        await pilot.click("#cancel")
        await pilot.pause()

        # details panel should keep same view and turn off editing
        assert details_panel.resource_view is view
        assert not details_panel.editing_enabled

        # displayed value should restore to original
        assert field.value == original_value

        # persisted data should remain unchanged
        with get_tui_client(resource_type) as client:
            persisted_resource = client.get(resource.id)

        assert persisted_resource is not None
        if resource_type is ResourceType.TASKS:
            assert isinstance(persisted_resource, Task)
            assert persisted_resource.title == original_value
        else:
            assert isinstance(persisted_resource, Project | Group)
            assert persisted_resource.name == original_value


# ---------------------------------------------------------------------------
# Resource deletion
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("resource_type", "resource_fixture", "view_type"),
    TEST_CASES,
)
async def test_delete_resource(
    tui_app: WhatToDoApp,
    request: pytest.FixtureRequest,
    resource_type: ResourceType,
    resource_fixture: str,
    view_type: type[Widget],
) -> None:
    """Delete an existing resource and verify the UI and persistence."""
    resource: Task | Project | Group = request.getfixturevalue(resource_fixture)

    async with tui_app.run_test() as pilot:
        # Select the resource from the tree.
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree
        node = find_tree_node(tree.root, resource_type, resource.id)
        assert node is not None

        tree.select_node(node)
        await pilot.pause()

        details_panel = tui_app.query_one(ResourceDetailsPanel)
        assert isinstance(details_panel.resource_view, view_type)

        # Capture the initial tree state.
        initial_nodes = read_tree_nodes(tree)
        assert (resource_type, resource.id) in initial_nodes

        with patch.object(
            tree_panel,
            "refresh_tree",
            wraps=tree_panel.refresh_tree,
        ) as refresh_tree:
            await pilot.click("#delete")
            await pilot.pause()
            refresh_tree.assert_called_once()  # The details panel should no longer display the deleted resource.

        assert not isinstance(details_panel.resource_view, view_type)
        assert not details_panel.editing_enabled

        # The deleted resource should no longer appear in the tree.
        tree = tree_panel.resource_tree
        current_nodes = read_tree_nodes(tree)
        assert (resource_type, resource.id) not in current_nodes
        assert current_nodes == initial_nodes - {(resource_type, resource.id)}

        # # Verify deletion from persistence.
        with (
            get_tui_client(resource_type) as client,
            pytest.raises(ResourceNotFoundError),
        ):
            client.get(resource.id)


@pytest.mark.asyncio
async def test_delete_last_resource_displays_fallback_view(
    tui_app: WhatToDoApp, persisted_group: Group
) -> None:
    """Deleting the final resource in the resource tree should show an empty view."""

    async with tui_app.run_test() as pilot:
        # Select the resource from the tree.
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree
        node = find_tree_node(tree.root, ResourceType.GROUPS, persisted_group.id)
        tree.select_node(node)
        await pilot.pause()

        # delete it
        await pilot.click("#delete")

        # verify the tree is empty
        current_nodes = read_tree_nodes(tree)
        assert current_nodes == set()

        # verify the fallback view is shown
        details_panel = tui_app.query_one(ResourceDetailsPanel)
        assert isinstance(details_panel.resource_view, NoResourceSelectedView)


# ---------------------------------------------------------------------------
# Moving resources / Assigning to different projects / groups
# ---------------------------------------------------------------------------


async def move_resource(
    pilot: Pilot[None],
    tree_panel: ResourceTreePanel,
    source: TreeNode[tuple[ResourceType, UUID]],
    destination: TreeNode[tuple[ResourceType, UUID]],
) -> None:
    """Move a resource to the selected destination."""
    tree = tree_panel.resource_tree

    if source.parent is not None:
        source.parent.expand()
    if destination.parent is not None:
        destination.parent.expand()
    destination.expand()
    await pilot.pause()

    tree.move_cursor(source)
    tree_panel.select_resource_to_move()
    await pilot.pause()

    tree.move_cursor(destination)
    assert tree.cursor_node is not None
    assert tree.cursor_node.data == destination.data
    tree_panel.complete_move()
    await pilot.pause()


@pytest.mark.asyncio
async def test_group_cannot_be_moved(
    tui_app: WhatToDoApp,
    persisted_group: Group,
) -> None:
    """Verify groups cannot be moved."""
    async with tui_app.run_test():
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree

        group_node = find_tree_node(tree.root, ResourceType.GROUPS, persisted_group.id)
        assert group_node is not None

        tree.move_cursor(group_node)
        tree_panel.select_resource_to_move()

        assert tui_app.application_state == ApplicationState.READ


@pytest.mark.asyncio
async def test_move_task_to_another_project(
    tui_app: WhatToDoApp,
    persisted_task: Task,
    another_persisted_project: Project,
) -> None:
    """Verify moving a task to another project."""
    async with tui_app.run_test() as pilot:
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree

        task_node = find_tree_node(tree.root, ResourceType.TASKS, persisted_task.id)
        destination = find_tree_node(
            tree.root, ResourceType.PROJECTS, another_persisted_project.id
        )
        assert task_node is not None and destination is not None

        with get_tui_client(ResourceType.TASKS) as client:
            task = client.get(persisted_task.id)
        assert task.project_id is None

        await move_resource(pilot, tree_panel, task_node, destination)

        with get_tui_client(ResourceType.TASKS) as client:
            task = client.get(persisted_task.id)
        assert task.project_id == another_persisted_project.id
        assert task.group_id == another_persisted_project.group_id
        assert tree.cursor_node is not None
        assert tree.cursor_node.data == (ResourceType.TASKS, persisted_task.id)


@pytest.mark.asyncio
async def test_move_task_to_another_group(
    tui_app: WhatToDoApp,
    persisted_task: Task,
    another_persisted_group: Group,
) -> None:
    """Verify moving a task to another group removes its project assignment."""
    async with tui_app.run_test() as pilot:
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree

        task_node = find_tree_node(tree.root, ResourceType.TASKS, persisted_task.id)
        destination = find_tree_node(
            tree.root, ResourceType.GROUPS, another_persisted_group.id
        )
        assert task_node is not None and destination is not None

        with get_tui_client(ResourceType.TASKS) as client:
            task = client.get(persisted_task.id)
        assert task.project_id is None

        await move_resource(pilot, tree_panel, task_node, destination)

        with get_tui_client(ResourceType.TASKS) as client:
            task = client.get(persisted_task.id)
        assert task.group_id == another_persisted_group.id
        assert task.project_id is None
        assert tree.cursor_node is not None
        assert tree.cursor_node.data == (ResourceType.TASKS, persisted_task.id)


@pytest.mark.asyncio
async def test_move_project_to_another_group(
    tui_app: WhatToDoApp,
    persisted_project: Project,
    another_persisted_group: Group,
    persisted_project_task: Task,
) -> None:
    """Verify moving a project moves its tasks to the destination group."""
    async with tui_app.run_test() as pilot:
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree

        project_node = find_tree_node(
            tree.root, ResourceType.PROJECTS, persisted_project.id
        )
        destination = find_tree_node(
            tree.root, ResourceType.GROUPS, another_persisted_group.id
        )
        assert project_node is not None and destination is not None

        with get_tui_client(ResourceType.PROJECTS) as client:
            project = client.get(persisted_project.id)
        with get_tui_client(ResourceType.TASKS) as client:
            task = client.get(persisted_project_task.id)

        assert project.group_id == persisted_project.group_id
        assert task.group_id == persisted_project.group_id
        assert task.project_id == persisted_project.id

        await move_resource(pilot, tree_panel, project_node, destination)

        with get_tui_client(ResourceType.PROJECTS) as client:
            project = client.get(persisted_project.id)
        with get_tui_client(ResourceType.TASKS) as client:
            task = client.get(persisted_project_task.id)

        assert project.group_id == another_persisted_group.id
        assert task.group_id == another_persisted_group.id
        assert task.project_id == persisted_project.id
        assert tree.cursor_node is not None
        assert tree.cursor_node.data == (ResourceType.PROJECTS, persisted_project.id)


@pytest.mark.asyncio
async def test_cancel_move_returns_to_read_mode(
    tui_app: WhatToDoApp,
    persisted_task: Task,
) -> None:
    """Verify cancelling a move returns the application to read mode."""
    async with tui_app.run_test() as pilot:
        tree_panel = tui_app.query_one(ResourceTreePanel)
        tree = tree_panel.resource_tree

        task_node = find_tree_node(tree.root, ResourceType.TASKS, persisted_task.id)
        assert task_node is not None

        if task_node.parent is not None:
            task_node.parent.expand()

        tree.move_cursor(task_node)
        tree_panel.select_resource_to_move()
        await pilot.pause()

        tree_panel.cancel_move_resource()
        await pilot.pause()

        assert tui_app.application_state == ApplicationState.READ
