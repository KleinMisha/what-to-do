"""Main TUI application widget: does orchestration between panels"""

from uuid import uuid4

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer

from what_to_do.tui.messages import (
    CreateResource,
    CreationCancelled,
    ResourceDeleted,
    ResourceSaved,
    ResourceSelected,
)
from what_to_do.tui.widgets.new_resource_modal import ModalResult, NewResourceModal
from what_to_do.tui.widgets.resource_details import ResourceDetailsPanel
from what_to_do.tui.widgets.resource_tree import ResourceTreePanel


class WhatToDoApp(App[None]):
    """Main application"""

    # Define your shortcuts: (key, action, description)
    BINDINGS = [  # noqa: RUF012
        ("q", "quit", "Quit the app"),
        ("ctrl+b", "toggle_tree", "Toggle resource tree"),
        ("n", "create_resource", "New item"),
        ("e", "edit_resource", "Edit"),
        ("d", "delete_resource", "Delete"),
        ("s", "save_resource", "Save"),
        ("c", "cancel_resource", "Cancel"),
    ]

    def compose(self) -> ComposeResult:
        with Horizontal():
            with Vertical(id="resource-tree-panel"):
                yield ResourceTreePanel()

            with Vertical(id="task-details"):
                yield ResourceDetailsPanel()

        yield Footer(id="keybindings")

    def action_toggle_tree(self) -> None:
        tree_panel = self.query_one(
            "#resource-tree-panel",
            Vertical,
        )
        tree_panel.display = not tree_panel.display

    def action_create_resource(self) -> None:
        """Start creation of new task/project/group by opening selector modal and bind callback defined below."""
        self.push_screen(NewResourceModal(), self.on_modal_dismissed)

    def on_modal_dismissed(self, selection: ModalResult) -> None:
        """Send selection to details panel, so it will trigger opening the appropriate view."""
        if selection is None:
            return

        new_id = uuid4()
        message = CreateResource(selection, new_id)
        details_panel = self.query_one(ResourceDetailsPanel)
        details_panel.post_message(message)

    @on(ResourceSelected)
    async def on_resource_selected(self, message: ResourceSelected) -> None:
        """View the details of the selected resource in the tree"""

        self.log(f"Selected: {message.resource_type} - {message.resource_id}")
        details_panel = self.query_one(ResourceDetailsPanel)
        await details_panel.set_resource(
            resource_type=message.resource_type,
            resource_id=message.resource_id,
        )

    @on(CreationCancelled)
    def on_creation_cancelled(self, message: CreationCancelled) -> None:
        """Details panel will already handle this message send by resource view. Trigger refresh of tree."""
        tree_panel = self.query_one(ResourceTreePanel)
        tree_panel.refresh_tree()

    @on(ResourceSaved)
    def on_resource_saved(self, message: ResourceSaved) -> None:
        """Trigger refresh of tree after database update and return to read-only mode"""

        tree_panel = self.query_one(ResourceTreePanel)
        tree_panel.refresh_tree()

        details_panel = self.query_one(ResourceDetailsPanel)
        details_panel.set_editing_mode(False)

    @on(ResourceDeleted)
    def on_resource_deleted(self, message: ResourceDeleted) -> None:

        tree_panel = self.query_one(ResourceTreePanel)
        tree_panel.refresh_tree()

        details_panel = self.query_one(ResourceDetailsPanel)
        details_panel.set_editing_mode(False)

    def action_edit_resource(self) -> None:
        """forwards action to ResourceDetailsPanel"""
        details_panel = self.query_one(ResourceDetailsPanel)
        details_panel.trigger_edit_mode()

    def action_delete_resource(self) -> None:
        """forwards action to ResourceDetailsPanel"""
        details_panel = self.query_one(ResourceDetailsPanel)
        details_panel.trigger_delete()

    def action_save_resource(self) -> None:
        """forwards action to ResourceDetailsPanel"""
        details_panel = self.query_one(ResourceDetailsPanel)
        details_panel.trigger_save()

    def action_cancel_resource(self) -> None:
        """forwards action to ResourceDetailsPanel"""
        details_panel = self.query_one(ResourceDetailsPanel)
        details_panel.trigger_cancel()
