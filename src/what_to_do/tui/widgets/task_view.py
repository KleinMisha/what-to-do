from typing import cast
from uuid import UUID

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, Label, Select, Static, TextArea

from what_to_do.client.group_clients import GroupClient
from what_to_do.tasks.models import Group, Priority, Project, ResourceType, Task
from what_to_do.tui.helpers import get_tui_client


class TaskView(Static):
    def __init__(self, resource_id: UUID) -> None:
        super().__init__()
        self.resource_id = resource_id

        # default mode: read
        self.editing_enabled: bool = False

        self._selected_group: UUID | None = None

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

            with Horizontal(classes="form-row", id="action-buttons"):
                yield Button("Edit", id="edit")
                yield Button("Save", id="save")
                yield Button("Delete", id="delete")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self._set_group_options()
        self._set_project_options()
        self._populate_details()
        self._apply_mode()

    def toggle_mode(self) -> None:
        self.editing_enabled = not self.editing_enabled
        self._apply_mode()

    def _populate_details(self) -> None:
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

        # buttons
        self.query_one("#edit", Button).display = not self.editing_enabled
        self.query_one("#save", Button).display = self.editing_enabled
        self.query_one("#delete", Button).display = not self.editing_enabled
        self.query_one("#cancel", Button).display = self.editing_enabled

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
