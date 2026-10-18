from typing import Protocol
from uuid import UUID

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widget import Widget
from textual.widgets import Button, Static

from what_to_do.tasks.models import ResourceType
from what_to_do.tui.widgets.no_op_view import NoResourceSelectedView
from what_to_do.tui.widgets.task_view import TaskView


class ResourceView(Protocol):
    def __init__(self, resource_id: UUID, editing_enabled: bool) -> None: ...
    def toggle_mode(self) -> None: ...
    def save(self) -> None: ...
    def cancel(self) -> None: ...
    def delete(self) -> None: ...
    def _populate_details(self) -> None: ...
    def _apply_mode(self) -> None: ...


RESOURCE_VIEWS: dict[ResourceType, type[ResourceView]] = {ResourceType.TASKS: TaskView}


class ResourceDetailsPanel(Static):
    """
    Display details of selected resource (Task, Project, Group).

    Toggle between Task, Project, Group.
    Let individual Task/Project/Group be responsible for switching between read and edit mode.
    """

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

    def toggle_mode(self) -> None:
        """Tell resource view to toggle between read and write mode"""
        self.editing_enabled = not self.editing_enabled
        self._apply_mode()
        self.resource_view.toggle_mode()

    def _apply_mode(self) -> None:
        """set button visibility depending on the actions required"""
        self.query_one("#edit", Button).display = not self.editing_enabled
        self.query_one("#delete", Button).display = not self.editing_enabled
        self.query_one("#save", Button).display = self.editing_enabled
        self.query_one("#cancel", Button).display = self.editing_enabled
