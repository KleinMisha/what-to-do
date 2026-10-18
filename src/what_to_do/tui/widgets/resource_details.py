from typing import Protocol
from uuid import UUID

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Static

from what_to_do.tasks.models import ResourceType
from what_to_do.tui.widgets.task_view import TaskView


class ResourceView(Protocol):
    def __init__(self, resource_id: UUID) -> None: ...
    def toggle_mode(self) -> None: ...
    def _populate_details(self) -> None: ...
    def _apply_mode(self) -> None: ...


class NoResourceSelectedView(Static):
    """A no-op version for when no resources are in the tree."""

    def __init__(self, resource_id: UUID | None) -> None:
        super().__init__("Select a resource to view its details.")
        self.resource_id = None

    def toggle_mode(self) -> None:
        pass

    def _populate_details(self) -> None:
        pass

    def _apply_mode(self) -> None:
        pass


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

    def compose(self) -> ComposeResult:
        assert isinstance(self.resource_view, Widget)
        yield self.resource_view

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
        self.resource_view = RESOURCE_VIEWS[resource_type](resource_id)
        assert isinstance(self.resource_view, Widget)
        await self.mount(self.resource_view)

    def toggle_mode(self) -> None:
        """Tell resource view to toggle between read and write mode"""
        self.resource_view.toggle_mode()
