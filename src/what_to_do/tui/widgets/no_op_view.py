"""No-op resource view for when no resource is selected"""

from uuid import UUID

from textual.widgets import Static


class NoResourceSelectedView(Static):
    """A no-op version for when no resources are in the tree."""

    def __init__(self, resource_id: UUID | None, editing_enabled: bool = False) -> None:
        super().__init__("Select a resource to view its details.")
        self.resource_id = None

    def toggle_mode(self) -> None:
        pass

    def save(self) -> None:
        pass

    def cancel(self) -> None:
        pass

    def delete(self) -> None:
        pass

    def _populate_details(self) -> None:
        pass

    def _apply_mode(self) -> None:
        pass
