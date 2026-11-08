from typing import Protocol
from uuid import UUID

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widget import Widget
from textual.widgets import Button, Static

from what_to_do.tasks.models import ResourceType
from what_to_do.tui.messages import (
    CreateResource,
    CreationCancelled,
    ResourceDeleted,
    ResourceSaved,
)
from what_to_do.tui.widgets.group_view import GroupView
from what_to_do.tui.widgets.no_op_view import NoResourceSelectedView
from what_to_do.tui.widgets.project_view import ProjectView
from what_to_do.tui.widgets.task_view import TaskView


class ResourceView(Protocol):
    def __init__(self, resource_id: UUID, editing_enabled: bool) -> None: ...
    def set_editing_mode(self, enabled: bool): ...
    def save(self) -> None: ...
    def cancel(self) -> None: ...
    def delete(self) -> None: ...


RESOURCE_VIEWS: dict[ResourceType, type[ResourceView]] = {
    ResourceType.TASKS: TaskView,
    ResourceType.PROJECTS: ProjectView,
    ResourceType.GROUPS: GroupView,
}


class ResourceDetailsPanel(Static):
    """
    Display details of selected resource (Task, Project, Group).

    Toggle between Task, Project, Group.
    Let individual Task/Project/Group be responsible for switching between read and edit mode.
    """

    BINDINGS = [  # noqa: RUF012
        ("e", "edit", "Edit"),
        ("d", "delete", "Delete"),
        ("s", "save", "Save"),
        ("c", "cancel", "Cancel"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.resource_view: ResourceView = NoResourceSelectedView(None)

        # default mode: read
        self.editing_enabled: bool = False

    def compose(self) -> ComposeResult:
        assert isinstance(self.resource_view, Widget)

        with Vertical(classes="resource-view"):
            yield self.resource_view

            with Horizontal(classes="form-row", id="action-buttons"):
                yield Button("Edit", id="edit")
                yield Button("Delete", id="delete")
                yield Button("Save", id="save")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self._apply_mode()

    async def set_resource(
        self, resource_type: ResourceType, resource_id: UUID
    ) -> None:
        """Replace current view with selected resource's view."""

        # for type hints: I know the views will also be a textual widget
        assert isinstance(self.resource_view, Widget)

        # detach the previously active widget
        if self.resource_view.is_attached:
            await self.resource_view.remove()

        # attach the new widget
        view = RESOURCE_VIEWS[resource_type]
        self.resource_view = view(resource_id, self.editing_enabled)

        assert isinstance(self.resource_view, Widget)
        await self.mount(self.resource_view)

    async def clear_resource(self) -> None:
        """Replace current view with No-Op value"""
        # for type hints: I know the views will also be a textual widget
        assert isinstance(self.resource_view, Widget)

        # detach the previously active widget
        if self.resource_view.is_attached:
            await self.resource_view.remove()

        # attach the No-op view
        self.resource_view = NoResourceSelectedView(None)
        await self.mount(self.resource_view)

        # set into read-mode
        self.set_editing_mode(False)

    def set_editing_mode(self, enabled: bool) -> None:
        """Sets the value of 'editing_enabled'"""
        self.editing_enabled = enabled
        self.resource_view.set_editing_mode(enabled)
        self._apply_mode()

    def toggle_mode(self) -> None:
        """Convenience method to toggle edit mode on/off"""
        self.set_editing_mode(not self.editing_enabled)

    def _apply_mode(self) -> None:
        """set button visibility depending on the actions required"""
        self.query_one("#edit", Button).display = not self.editing_enabled
        self.query_one("#delete", Button).display = not self.editing_enabled
        self.query_one("#save", Button).display = self.editing_enabled
        self.query_one("#cancel", Button).display = self.editing_enabled

    @on(Button.Pressed, "#edit")
    def on_edit_pressed(self) -> None:
        self._trigger_edit_mode()

    @on(Button.Pressed, "#delete")
    def on_delete_pressed(self) -> None:
        self._trigger_delete()

    @on(Button.Pressed, "#save")
    def on_save_pressed(self) -> None:
        self._trigger_save()

    @on(Button.Pressed, "#cancel")
    def on_cancel_pressed(self) -> None:
        self._trigger_cancel()

    def action_edit(self) -> None:
        self._trigger_edit_mode()

    def action_delete(self) -> None:
        self._trigger_delete()

    def action_save(self) -> None:
        self._trigger_save()

    def action_cancel(self) -> None:
        self._trigger_cancel()

    @on(ResourceSaved)
    def on_resource_saved(self, message: ResourceSaved) -> None:
        """Switch back to reading mode when done updating / creating a resource."""
        self.set_editing_mode(False)

    @on(CreationCancelled)
    async def on_resource_creation_cancelled(self, message: CreationCancelled) -> None:
        """Cancelled midway entering fields for a new resource. Turn view back into no-op"""
        await self.clear_resource()

    @on(CreateResource)
    async def on_create_resource(self, message: CreateResource) -> None:
        """Start creating new resource of the type selected"""
        await self.set_resource(
            resource_type=message.resource_type,
            resource_id=message.resource_id,
        )
        self.set_editing_mode(True)

    @on(ResourceDeleted)
    async def on_resource_deleted(self, message: ResourceDeleted) -> None:
        """Revert back to no-op view after deleting in-focus resource."""
        await self.clear_resource()
        self.app: App[None]
        self.app.post_message(
            ResourceDeleted(
                resource_id=message.resource_id,
                resource_type=message.resource_type,
            )
        )

    def _trigger_edit_mode(self) -> None:
        """trigger entering edit mode"""
        self.set_editing_mode(True)

    def _trigger_delete(self) -> None:
        """trigger resource deletion"""
        self.resource_view.delete()

    def _trigger_save(self) -> None:
        """trigger saving resource"""
        self.resource_view.save()
        self.set_editing_mode(False)

    def _trigger_cancel(self) -> None:
        """trigger cancellation"""
        self.resource_view.cancel()
        self.set_editing_mode(False)
