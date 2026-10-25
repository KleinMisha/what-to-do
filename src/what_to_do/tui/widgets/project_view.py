from typing import cast
from uuid import UUID

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Input, Label, Select, Static, TextArea

from what_to_do.client.project_clients import ProjectClient
from what_to_do.tasks.models import Group, Project, ResourceType
from what_to_do.tui.helpers import get_tui_client
from what_to_do.tui.messages import CreationCancelled, ResourceDeleted, ResourceSaved


class ProjectView(Static):
    def __init__(self, resource_id: UUID, editing_enabled: bool) -> None:
        super().__init__()
        self.resource_id = resource_id
        self.editing_enabled = editing_enabled

    def compose(self) -> ComposeResult:
        with Vertical(classes="form"):
            with Vertical(classes="field"):
                yield Label("Name")
                yield Input(id="project-name", classes="text-input-field")

            with Vertical(classes="field"):
                yield Label("Description")
                yield TextArea(
                    id="project-description",
                    classes="text-input-field",
                    text="Detailed description (optional)",
                )
            with Vertical(classes="field"):
                yield Label("Group")
                yield Select(
                    options=[],
                    prompt="assign to group",
                    allow_blank=True,
                    id="project-group-field",
                    classes="dropdown-field",
                )

    def on_mount(self) -> None:
        self._set_group_options()
        if not self._is_new():
            self._populate_fields()
        self._apply_mode()

    def set_editing_mode(self, enabled: bool) -> None:
        """set value of 'editing_enabled'"""
        self.editing_enabled = enabled
        self._apply_mode()

    def save(self) -> None:
        """Persist the Project"""

        project = self._read_fields()
        if project is None:
            return

        with get_tui_client(ResourceType.PROJECTS) as client:
            assert isinstance(client, ProjectClient)

            if self._is_new():
                client.create(
                    id=self.resource_id,
                    group_id=project.group_id,
                    name=project.name,
                    description=project.description,
                )
            else:
                client.update(
                    id=self.resource_id,
                    group_id=project.group_id,
                    name=project.name,
                    description=project.description,
                )

        # post message to signal other panels
        self.post_message(ResourceSaved(ResourceType.PROJECTS, self.resource_id))

    def cancel(self) -> None:
        """Revert back to previous and exit edit mode."""

        # for a resource that would be added --> do not do anything and tell panel to 'close' this view
        if self._is_new():
            self.post_message(CreationCancelled())
            return

        # populate fields using persisted values
        self._populate_fields()

    def delete(self) -> None:
        """Delete the project"""
        with get_tui_client(ResourceType.PROJECTS) as client:
            assert isinstance(client, ProjectClient)
            client.delete(self.resource_id)
            # post message to signal other panels
            self.post_message(ResourceDeleted(ResourceType.PROJECTS, self.resource_id))

    def _get_group_options(self) -> list[tuple[str, UUID]]:
        """Return group names and IDs:
        Textual Select uses options defined as "(label, value)". Hence, we can use the group name as the display name, and the UUID as unique data
        associated to the choice.
        """
        with get_tui_client(ResourceType.GROUPS) as client:
            groups: list[Group] = client.get_all()

        return [(group.name, group.id) for group in groups]

    def _set_group_options(self) -> None:
        """set options for Select widget"""
        dropdown = cast(Select[UUID], self.query_one("#project-group-field", Select))
        dropdown.set_options(self._get_group_options())

    def _populate_fields(self) -> None:
        """Populate values for selected Task"""

        # fetch the resource
        with get_tui_client(ResourceType.PROJECTS) as client:
            project: Project = client.get(self.resource_id)

        # populate the fields

        # name and description
        self.query_one("#project-name", Input).value = project.name
        self.query_one("#project-description", TextArea).text = (
            project.description or ""
        )
        group_dropdown = cast(
            Select[UUID], self.query_one("#project-group-field", Select)
        )
        group_dropdown.value = project.group_id

    def _read_fields(self) -> Project | None:
        """Read values from inputs and create a Project if all required fields have valid entries."""
        name = self.query_one("#project-name", Input).value.strip()
        if not name:
            self.notify("Please enter a name.", severity="error")
            return None

        description = self.query_one("#project-description", TextArea).text.strip()
        group_id = cast(
            Select[UUID], self.query_one("#project-group-field", Select)
        ).value
        if not isinstance(group_id, UUID):
            self.notify("Please enter a group.", severity="error")
            return None
        return Project(
            id=self.resource_id,
            group_id=group_id,
            name=name,
            description=description,
        )

    def _is_new(self) -> bool:
        """check if resource of given ID does not already exists"""
        with get_tui_client(ResourceType.PROJECTS) as client:
            assert isinstance(client, ProjectClient)
            existing_projects = client.get_all()
        existing_ids = [project.id for project in existing_projects]
        return self.resource_id not in existing_ids

    def _apply_mode(self) -> None:
        """Apply editable state to form"""
        # name and description
        self.query_one("#project-name", Input).disabled = not self.editing_enabled
        self.query_one(
            "#project-description", TextArea
        ).read_only = not self.editing_enabled

        # dropdowns
        self.query_one(
            "#project-group-field", Select
        ).disabled = not self.editing_enabled
