from typing import cast
from uuid import UUID

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Input, Label, Select, Static, TextArea

from what_to_do.client.group_clients import GroupClient
from what_to_do.client.task_clients import TaskClient
from what_to_do.tasks.models import Group, Priority, Project, ResourceType, Task
from what_to_do.tui.helpers import get_tui_client
from what_to_do.tui.messages import CreationCancelled, ResourceDeleted, ResourceSaved


class TaskView(Static):
    def __init__(self, resource_id: UUID, editing_enabled: bool = False) -> None:
        super().__init__()
        self.resource_id = resource_id
        self._selected_group: UUID | None = None
        self.editing_enabled = editing_enabled

    def compose(self) -> ComposeResult:
        with Vertical(classes="form"):
            with Vertical(classes="field"):
                yield Label("Title")
                yield Input(id="task-title", classes="text-input-field")

            with Vertical(classes="field"):
                yield Label("Description")
                yield TextArea(
                    id="task-description",
                    classes="text-input-field",
                    text="Detailed description (optional)",
                )

            with Horizontal(classes="form-row"):
                with Vertical(classes="field"):
                    yield Label("Group")
                    yield Select(
                        options=[],
                        prompt="assign to group",
                        allow_blank=True,
                        id="task-group-field",
                        classes="dropdown-field",
                    )

                with Vertical(classes="field"):
                    yield Label("Project")
                    yield Select(
                        options=[],
                        prompt="assign to project (optional)",
                        allow_blank=True,
                        id="task-project-field",
                        classes="dropdown-field",
                    )

            with Vertical(classes="field"):
                yield Label("Priority")
                yield Select(
                    options=self._get_priority_options(),
                    prompt="set priority (optional)",
                    allow_blank=True,
                    id="task-priority-field",
                    classes="dropdown-field",
                )

    def on_mount(self) -> None:
        self._set_group_options()
        self._set_project_options()
        if not self._is_new():
            self._populate_fields()
        self._apply_mode()

    def set_editing_mode(self, enabled: bool) -> None:
        """set value of 'editing_enabled'"""
        self.editing_enabled = enabled
        self._apply_mode()

    def save(self) -> None:
        """persist the Task"""

        task = self._read_fields()
        if task is None:
            return

        with get_tui_client(ResourceType.TASKS) as client:
            assert isinstance(client, TaskClient)

            if self._is_new():
                client.create(
                    id=self.resource_id,
                    group_id=task.group_id,
                    project_id=task.project_id,
                    title=task.title,
                    description=task.description,
                    priority=task.priority,
                )
            else:
                client.update(
                    id=self.resource_id,
                    group_id=task.group_id,
                    project_id=task.project_id,
                    title=task.title,
                    description=task.description,
                    priority=task.priority,
                )

            # post message to signal other panels
            self.post_message(ResourceSaved(ResourceType.TASKS, self.resource_id))

    def cancel(self) -> None:
        """Revert back to previous and exit edit mode."""

        # for a resource that would be added --> do not do anything and tell panel to 'close' this view
        if self._is_new():
            self.post_message(CreationCancelled())
            return

        # populate fields using persisted values
        self._populate_fields()

    def delete(self) -> None:
        """Delete the task"""
        with get_tui_client(ResourceType.TASKS) as client:
            assert isinstance(client, TaskClient)
            client.delete(self.resource_id)
            # post message to signal other panels
            self.post_message(ResourceDeleted(ResourceType.TASKS, self.resource_id))

    def _populate_fields(self) -> None:
        """Populate values for selected Task"""

        # fetch the resource
        with get_tui_client(ResourceType.TASKS) as client:
            task: Task = client.get(self.resource_id)

        # populate the fields

        # title and description
        self.query_one("#task-title", Input).value = task.title
        self.query_one("#task-description", TextArea).text = task.description or ""

        # group
        group_dropdown = cast(Select[UUID], self.query_one("#task-group-field", Select))
        group_dropdown.value = task.group_id

        # project
        self._set_project_options(group_id=task.group_id)
        project_dropdown = cast(
            Select[UUID], self.query_one("#task-project-field", Select)
        )
        if task.project_id is not None:
            project_dropdown.value = task.project_id
        else:
            project_dropdown.clear()

        # priority
        priority_dropdown = cast(
            Select[Priority], self.query_one("#task-priority-field", Select)
        )
        if task.priority is not None:
            priority_dropdown.value = task.priority
        else:
            priority_dropdown.clear()

    def _read_fields(self) -> Task | None:
        """Read values from inputs and create a Task if all required fields have valid entries."""
        title = self.query_one("#task-title", Input).value.strip()
        if not title:
            self.notify("Please enter a title.", severity="error")
            return None

        description = self.query_one("#task-description", TextArea).text.strip()
        group_id = cast(Select[UUID], self.query_one("#task-group-field", Select)).value
        if not isinstance(group_id, UUID):
            self.notify("Please enter a group.", severity="error")
            return None

        project_selection = cast(
            Select[UUID], self.query_one("#task-project-field", Select)
        ).value
        project_id = project_selection if isinstance(project_selection, UUID) else None
        priority_selection = cast(
            Select[Priority], self.query_one("#task-priority-field", Select)
        ).value
        priority = (
            priority_selection if isinstance(priority_selection, Priority) else None
        )
        return Task(
            id=self.resource_id,
            group_id=group_id,
            project_id=project_id,
            title=title,
            description=description,
            priority=priority,
        )

    def _is_new(self) -> bool:
        """check if resource of given ID does not already exists"""
        with get_tui_client(ResourceType.TASKS) as client:
            assert isinstance(client, TaskClient)
            existing_tasks = client.get_all()
        existing_task_ids = [task.id for task in existing_tasks]
        return self.resource_id not in existing_task_ids

    def _apply_mode(self) -> None:
        """Apply editable state to form"""

        # title and description
        self.query_one("#task-title", Input).disabled = not self.editing_enabled
        self.query_one(
            "#task-description", TextArea
        ).read_only = not self.editing_enabled

        # dropdowns
        self.query_one("#task-group-field", Select).disabled = not self.editing_enabled
        self.query_one(
            "#task-project-field", Select
        ).disabled = not self.editing_enabled
        self.query_one(
            "#task-priority-field", Select
        ).disabled = not self.editing_enabled

    def _get_group_options(self) -> list[tuple[str, UUID]]:
        """Return group names and IDs:
        Textual Select uses options defined as "(label, value)". Hence, we can use the group name as the display name, and the UUID as unique data
        associated to the choice.
        """
        with get_tui_client(ResourceType.GROUPS) as client:
            groups: list[Group] = client.get_all()

        return [(group.name, group.id) for group in groups]

    def _get_project_options(self, group_id: UUID) -> list[tuple[str, UUID]]:
        """Return the project names and IDs assigned to the given group"""

        with get_tui_client(ResourceType.GROUPS) as client:
            assert isinstance(client, GroupClient)
            projects: list[Project] = client.list_projects(group_id)

        return [(project.name, project.id) for project in projects]

    def _set_group_options(self) -> None:
        """set options for Select widget"""
        dropdown = cast(Select[UUID], self.query_one("#task-group-field", Select))
        dropdown.set_options(self._get_group_options())

    def _set_project_options(self, group_id: UUID | None = None) -> None:
        """set options for Select widget"""
        dropdown = cast(Select[UUID], self.query_one("#task-project-field", Select))

        if group_id == self._selected_group:
            return

        if group_id is None:
            dropdown.set_options([])
            dropdown.clear()
            dropdown.disabled = True
            return

        options = self._get_project_options(group_id)
        dropdown.set_options(options)
        self._selected_group = group_id

    def _get_priority_options(self) -> list[tuple[str, Priority]]:
        """Return all options as set by Priority enum."""
        return [(p.name, p) for p in Priority]

    @on(Select.Changed, "#task-group-field")
    def on_group_changed(self, event: Select.Changed) -> None:
        """When selecting the group, recompute the available projects."""

        group_id = cast(UUID, event.value)
        if group_id is Select.NULL:
            self._set_project_options(None)
            return

        self._set_project_options(group_id)
