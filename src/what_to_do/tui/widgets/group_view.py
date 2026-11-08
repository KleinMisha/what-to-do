from typing import cast
from uuid import UUID

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Input, Label, Static

from what_to_do.client.group_clients import GroupClient
from what_to_do.tasks.models import Group, ResourceType
from what_to_do.tui.helpers import get_tui_client
from what_to_do.tui.messages import CreationCancelled, ResourceDeleted, ResourceSaved


class GroupView(Static):
    def __init__(self, resource_id: UUID, editing_enabled: bool) -> None:
        super().__init__()
        self.resource_id = resource_id
        self.editing_enabled = editing_enabled

    def compose(self) -> ComposeResult:
        with Vertical(classes="form field"):
            yield Label("Name")
            yield Input(id="group-name", classes="text-input-field")

    def on_mount(self) -> None:
        if not self._is_new():
            self._populate_fields()
        self._apply_mode()

    def set_editing_mode(self, enabled: bool) -> None:
        """set value of 'editing_enabled'"""
        self.editing_enabled = enabled
        self._apply_mode()

    def save(self) -> None:
        """Persist the Group"""

        group = self._read_fields()
        if group is None:
            return

        with get_tui_client(ResourceType.GROUPS) as client:
            assert isinstance(client, GroupClient)

            if self._is_new():
                client.create(
                    id=self.resource_id,
                    name=group.name,
                )
            else:
                client.update(
                    id=self.resource_id,
                    name=group.name,
                )

        # post message to signal other panels
        self.post_message(ResourceSaved(ResourceType.GROUPS, self.resource_id))

    def cancel(self) -> None:
        """Revert back to previous and exit edit mode."""

        # for a resource that would be added --> do not do anything and tell panel to 'close' this view
        if self._is_new():
            self.post_message(CreationCancelled())
            return

        # populate fields using persisted values
        self._populate_fields()

    def delete(self) -> None:
        """Delete the group"""
        with get_tui_client(ResourceType.GROUPS) as client:
            client = cast(GroupClient, client)
            client.delete(self.resource_id)

            # post message to signal other panels
            self.post_message(ResourceDeleted(ResourceType.GROUPS, self.resource_id))

    def _populate_fields(self) -> None:
        """Populate values for selected Task"""

        # fetch the resource
        with get_tui_client(ResourceType.GROUPS) as client:
            group: Group = client.get(self.resource_id)

        # populate the fields

        # name and description
        self.query_one("#group-name", Input).value = group.name

    def _read_fields(self) -> Group | None:
        """Read values from inputs and create a Group if all required fields have valid entries."""
        name = self.query_one("#group-name", Input).value.strip()
        if not name:
            self.notify("Please enter a name.", severity="error")
            return None

        return Group(id=self.resource_id, name=name)

    def _is_new(self) -> bool:
        """check if resource of given ID does not already exists"""
        with get_tui_client(ResourceType.GROUPS) as client:
            assert isinstance(client, GroupClient)
            existing_projects = client.get_all()
        existing_ids = [project.id for project in existing_projects]
        return self.resource_id not in existing_ids

    def _apply_mode(self) -> None:
        """Apply editable state to form"""
        # name and description
        self.query_one("#group-name", Input).disabled = not self.editing_enabled
