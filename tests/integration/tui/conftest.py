from collections.abc import Generator
from contextlib import contextmanager
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from what_to_do.client.group_clients import GroupClient
from what_to_do.client.project_clients import ProjectClient
from what_to_do.client.task_clients import TaskClient
from what_to_do.tasks.models import Group, Project, ResourceType, Task
from what_to_do.tui.app import WhatToDoApp
from what_to_do.tui.helpers import get_tui_client


@pytest.fixture
def tui_app(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[WhatToDoApp]:
    """Override the TUI's database session and create the application."""

    @contextmanager
    def _override_db_session(_: str) -> Generator[Session]:
        yield db_session

    monkeypatch.setattr(
        "what_to_do.client.factory.db_session",
        _override_db_session,
    )

    yield WhatToDoApp()


@pytest.fixture
def persisted_group(mock_group: Group) -> Group:
    with get_tui_client(ResourceType.GROUPS) as client:
        assert isinstance(client, GroupClient)
        return client.create(
            id=mock_group.id,
            name=mock_group.name,
        )


@pytest.fixture
def persisted_project(persisted_group: Group, mock_project: Project) -> Project:
    with get_tui_client(ResourceType.PROJECTS) as client:
        assert isinstance(client, ProjectClient)
        return client.create(
            id=mock_project.id,
            name=mock_project.name,
            group_id=persisted_group.id,
        )


@pytest.fixture
def persisted_task(persisted_group: Group, mock_task: Task) -> Task:
    with get_tui_client(ResourceType.TASKS) as client:
        assert isinstance(client, TaskClient)
        return client.create(
            id=mock_task.id,
            group_id=persisted_group.id,
            title=mock_task.title,
            description=mock_task.description,
        )


@pytest.fixture
def persisted_project_task(
    persisted_project: Project,
    persisted_group: Group,
    mock_task: Task,
) -> Task:
    with get_tui_client(ResourceType.TASKS) as client:
        assert isinstance(client, TaskClient)
        return client.create(
            id=mock_task.id,
            project_id=persisted_project.id,
            group_id=persisted_group.id,
            title=mock_task.title,
            description=mock_task.description,
        )


@pytest.fixture
def another_persisted_group(mock_group: Group) -> Group:
    group = Group(id=uuid4(), name="Another group")
    with get_tui_client(ResourceType.GROUPS) as client:
        assert isinstance(client, GroupClient)
        return client.create(id=group.id, name=group.name)


@pytest.fixture
def another_persisted_project(
    another_persisted_group: Group,
    mock_project: Project,
) -> Project:
    with get_tui_client(ResourceType.PROJECTS) as client:
        assert isinstance(client, ProjectClient)
        return client.create(
            id=uuid4(),
            name="Another project",
            group_id=another_persisted_group.id,
        )


@pytest.fixture
def another_persisted_task(another_persisted_group: Group) -> Task:

    with get_tui_client(ResourceType.TASKS) as client:
        assert isinstance(client, TaskClient)
        return client.create(
            id=uuid4(),
            group_id=another_persisted_group.id,
            title="Another Mock task",
            description="This is a yet another mock task that is super duper important. ",
        )
