from typing import cast
from uuid import UUID, uuid4

import pytest
from textual.widgets import Tree

from tests.integration.tui.helpers import capture_messages, find_tree_node
from what_to_do.client.group_clients import GroupClient
from what_to_do.tasks.models import Group, Project, ResourceType, Task
from what_to_do.tui.app import WhatToDoApp
from what_to_do.tui.helpers import get_tui_client
from what_to_do.tui.messages import ResourceSelected
from what_to_do.tui.widgets.resource_tree import ResourceTreePanel


@pytest.mark.asyncio
async def test_projects_appear_under_their_groups(
    tui_app: WhatToDoApp,
    persisted_project: Project,
) -> None:
    """Project node is a child of the group node it is associated to."""
    async with tui_app.run_test() as _:
        tree = cast(
            Tree[tuple[ResourceType, UUID]],
            tui_app.query_one("#resource-tree", Tree),
        )
        group_node = find_tree_node(
            tree.root,
            ResourceType.GROUPS,
            persisted_project.group_id,
        )
        project_node = find_tree_node(
            tree.root,
            ResourceType.PROJECTS,
            persisted_project.id,
        )
        assert group_node is not None
        assert project_node is not None
        assert project_node in group_node.children


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("task_fixture", "expected_parent_type"),
    [
        ("persisted_task", ResourceType.GROUPS),  # standalone task
        ("persisted_project_task", ResourceType.PROJECTS),  # task below a project
    ],
)
async def test_tasks_appear_under_their_correct_parents(
    tui_app: WhatToDoApp,
    request: pytest.FixtureRequest,
    task_fixture: str,
    expected_parent_type: ResourceType,
) -> None:
    """Tasks can have either a Group or Project as their parent depending on their assignment."""
    task: Task = request.getfixturevalue(task_fixture)
    parent_id: UUID = task.project_id if task.project_id else task.group_id
    async with tui_app.run_test() as _:
        tree = cast(
            Tree[tuple[ResourceType, UUID]],
            tui_app.query_one("#resource-tree", Tree),
        )
        parent_node = find_tree_node(tree.root, expected_parent_type, parent_id)
        task_node = find_tree_node(tree.root, ResourceType.TASKS, task.id)
        assert task_node is not None
        assert parent_node is not None
        assert task_node in parent_node.children


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("resource_fixture", "resource_type"),
    [
        ("persisted_group", ResourceType.GROUPS),
        ("persisted_project", ResourceType.PROJECTS),
        ("persisted_task", ResourceType.TASKS),
        ("persisted_project_task", ResourceType.TASKS),
    ],
)
async def test_selecting_resource_emits_resource_selected(
    tui_app: WhatToDoApp,
    request: pytest.FixtureRequest,
    resource_fixture: str,
    resource_type: ResourceType,
) -> None:
    """Selection of node in the tree view should emit signal with id and resource type."""

    # evaluate fixture to receive the return (the resource itself)
    resource: Task | Project | Group = request.getfixturevalue(resource_fixture)

    # run application in test mode
    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceTreePanel)
        tree = cast(
            Tree[tuple[ResourceType, UUID]],
            tui_app.query_one("#resource-tree", Tree),
        )
        selected_node = find_tree_node(
            parent=tree.root,
            resource_type=resource_type,
            resource_id=resource.id,
        )

        # perform action and capture messages
        with capture_messages(panel) as received_messages:
            tree.select_node(selected_node)
            await pilot.pause()

        # Check that message made it to list
        assert any(
            isinstance(message, ResourceSelected)
            and message.resource_type == resource_type
            and message.resource_id == resource.id
            for message in received_messages
        )


@pytest.mark.asyncio
async def test_empty_tree_displays_message(
    tui_app: WhatToDoApp,
) -> None:
    """Check empty message widget is visible if tree has no nodes"""

    async with tui_app.run_test() as _:
        panel = tui_app.query_one(ResourceTreePanel)

        tree = cast(
            Tree[tuple[ResourceType, UUID]],
            tui_app.query_one("#resource-tree", Tree),
        )
        empty_message = panel.empty_tree_message

        assert empty_message.display is True
        assert tree.display is False
        assert len(tree.root.children) == 0


@pytest.mark.asyncio
async def test_refresh_tree_reflects_new_resources(
    tui_app: WhatToDoApp,
    persisted_group: Group,
) -> None:
    new_group = Group(id=uuid4(), name="New group")

    async with tui_app.run_test() as pilot:
        panel = tui_app.query_one(ResourceTreePanel)

        tree = cast(
            Tree[tuple[ResourceType, UUID]],
            tui_app.query_one("#resource-tree", Tree),
        )

        # Initially, the new group should not exist in the tree.
        assert find_tree_node(tree.root, ResourceType.GROUPS, new_group.id) is None

        # Persist a new group.
        with get_tui_client(ResourceType.GROUPS) as client:
            assert isinstance(client, GroupClient)
            client.create(id=new_group.id, name=new_group.name)

        # Refresh the tree.
        panel.refresh_tree()
        await pilot.pause()

        # Both groups should now appear.
        previous_group_node = find_tree_node(
            tree.root, ResourceType.GROUPS, persisted_group.id
        )
        new_group_node = find_tree_node(tree.root, ResourceType.GROUPS, new_group.id)
        assert new_group_node is not None
        assert previous_group_node is not None
