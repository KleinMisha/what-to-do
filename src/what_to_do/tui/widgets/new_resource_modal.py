from typing import cast

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label, Select

from what_to_do.tasks.models import ResourceType

type ModalResult = ResourceType | None


class NewResourceModal(ModalScreen[ModalResult]):
    """Modal to select the type of resource to create."""

    BINDINGS = [  # noqa: RUF012
        ("cmd+enter", "confirm", "Confirm"),
        ("c", "cancel", "Cancel and close"),
    ]

    def compose(self) -> ComposeResult:
        with Vertical(classes="field", id="new-resource-dialog"):
            yield Label("What resource to create?")
            yield Select(
                options=[
                    ("Group", ResourceType.GROUPS),
                    ("Project", ResourceType.PROJECTS),
                    ("Task", ResourceType.TASKS),
                ],
                allow_blank=True,
                classes="dropdown",
                id="resource-type",
            )
            with Horizontal(classes="form-row", id="action-buttons"):
                yield Button("OK", id="OK", variant="success")
                yield Button("Cancel", id="cancel", variant="error")

    def _confirm_selection(self) -> None:
        """send selection back to main application orchestrator"""
        selection = cast(
            Select[ModalResult], self.query_one("#resource-type", Select)
        ).value
        if isinstance(selection, ResourceType):
            self.dismiss(selection)

    def _close_without_selection(self) -> None:
        """close modal and signal to application no selection has been made"""
        self.dismiss(None)

    def action_confirm(self) -> None:
        """trigger confirmation"""
        self._confirm_selection()

    def action_cancel(self) -> None:
        """trigger cancellation"""
        self._close_without_selection()

    @on(Button.Pressed, "#OK")
    def on_ok_pressed(self) -> None:
        """trigger confirmation"""
        self._confirm_selection()

    @on(Button.Pressed, "#cancel")
    def on_cancel_pressed(self) -> None:
        """trigger cancellation"""
        self._close_without_selection()
