"""Main TUI application widget: does orchestration between panels"""

from enum import Enum, auto
from uuid import uuid4

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer

from what_to_do.tui.messages import (
    CreateResource,
    CreationCancelled,
    MoveModeChanged,
    ResourceDeleted,
    ResourceSaved,
    ResourceSelected,
)
from what_to_do.tui.palette import PALETTE
from what_to_do.tui.widgets.new_resource_modal import ModalResult, NewResourceModal
from what_to_do.tui.widgets.resource_details import ResourceDetailsPanel
from what_to_do.tui.widgets.resource_tree import ResourceTreePanel


class ApplicationState(Enum):
    READ = auto()
    EDIT = auto()
    MOVE = auto()


ALLOWED_ACTIONS: dict[ApplicationState, set[str]] = {
    ApplicationState.READ: {
        "quit",
        "toggle_tree",
        "create_resource",
        "edit_resource",
        "delete_resource",
        "move_resource",
        "focus_next",
        "focus_previous",
    },
    ApplicationState.EDIT: {
        "quit",
        "toggle_tree",
        "save_resource",
        "cancel_edit_resource",
        "focus_next",
        "focus_previous",
    },
    ApplicationState.MOVE: {
        "move_resource",
        "cancel_move_resource",
        "focus_next",
        "focus_previous",
    },
}


class WhatToDoApp(App[None]):
    """Main application"""

    CSS_PATH = "styles.tcss"

    # Define your shortcuts: (key, action, description)
    BINDINGS = [  # noqa: RUF012
        ("q", "quit", "Quit the app"),
        ("ctrl+b", "toggle_tree", "Toggle resource tree"),
        ("n", "create_resource", "New item"),
        ("e", "edit_resource", "Edit"),
        ("d", "delete_resource", "Delete"),
        ("s", "save_resource", "Save"),
        ("c", "cancel_edit_resource", "Cancel edit"),
        ("m", "move_resource", "Move"),
        ("Escape", "cancel_move_resource", "Cancel move"),
    ]

    def __init__(self) -> None:
        self.application_state: ApplicationState = ApplicationState.READ
        self._move_mode_active: bool = False
        super().__init__()
        self.register_theme(PALETTE)
        self.theme = PALETTE.name

    def compose(self) -> ComposeResult:
        with Horizontal():
            with Vertical(id="resource-tree-panel"):
                yield ResourceTreePanel()

            with Vertical(id="task-details"):
                yield ResourceDetailsPanel()

        yield Footer(id="keybindings")

    def set_application_state(self, state: ApplicationState) -> None:
        """Switch between states

        READ: Default when simply navigating
        EDIT: Adjusting the contents of a resource
        MOVE: Assigning a task / project

        sets the state of the application + that of child panels
        """

        self.application_state = state
        details_panel = self.query_one(ResourceDetailsPanel)
        tree_panel = self.query_one(ResourceTreePanel)
        details_panel.set_editing_mode(state == ApplicationState.EDIT)
        details_panel.set_buttons_enabled(state != ApplicationState.MOVE)
        tree_panel.set_move_mode(state == ApplicationState.MOVE)

        self.refresh_bindings()

    def on_modal_dismissed(self, selection: ModalResult) -> None:
        """Send selected resource type to created to details panel, so it will trigger opening the appropriate view."""
        if selection is None:
            return

        self.set_application_state(ApplicationState.EDIT)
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

        self.set_application_state(ApplicationState.READ)

    @on(ResourceDeleted)
    def on_resource_deleted(self, message: ResourceDeleted) -> None:

        tree_panel = self.query_one(ResourceTreePanel)
        tree_panel.refresh_tree()

        self.set_application_state(ApplicationState.READ)

    @on(MoveModeChanged)
    def on_move_mode_changed(self, message: MoveModeChanged) -> None:
        """Pass on message from ResourceTreePanel to ResourceDetailsPanel"""
        self.set_application_state(
            ApplicationState.MOVE if message.active else ApplicationState.READ
        )

    def action_toggle_tree(self) -> None:
        """collapse/expand tree panel"""
        tree_panel = self.query_one(
            "#resource-tree-panel",
            Vertical,
        )
        tree_panel.display = not tree_panel.display

    def action_create_resource(self) -> None:
        """Start creation of new task/project/group by opening selector modal and bind callback defined below."""
        self.push_screen(NewResourceModal(), self.on_modal_dismissed)

    def action_edit_resource(self) -> None:
        """forwards action to ResourceDetailsPanel"""
        self.set_application_state(ApplicationState.EDIT)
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

    def action_cancel_edit_resource(self) -> None:
        """forwards action to ResourceDetailsPanel"""
        self.set_application_state(ApplicationState.READ)
        details_panel = self.query_one(ResourceDetailsPanel)
        details_panel.trigger_cancel()

    def action_move_resource(self) -> None:
        """forwards action to ResourceTreePanel
        NOTE: Use the inverse of the current state to set the next state of the tree panel
        """
        tree_panel = self.query_one(ResourceTreePanel)
        tree_panel.set_move_mode(self.application_state != ApplicationState.MOVE)

    def action_cancel_move_resource(self) -> None:
        """forwards the action to ResourceTreePanel"""
        tree_panel = self.query_one(ResourceTreePanel)
        tree_panel.cancel_move_resource()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        """Overwrite Textual method to define actions active in each of the application states"""

        return action in ALLOWED_ACTIONS[self.application_state]
