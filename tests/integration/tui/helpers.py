from collections.abc import Generator
from contextlib import contextmanager
from unittest.mock import patch
from uuid import UUID

from textual.message import Message
from textual.message_pump import MessagePump
from textual.widgets import Tree
from textual.widgets.tree import TreeNode

from what_to_do.tasks.models import ResourceType


@contextmanager
def capture_messages(source: MessagePump) -> Generator[list[Message]]:
    """Capture any posted messages by a source widget/application in a list while preserving normal message processing."""

    messages: list[Message] = []

    # store here, as we will patch `source.post_message` below
    original_post_message = source.post_message

    def record_message(message: Message) -> bool:
        """patch `.post_message` with this method that first stores the posted message into a list"""
        messages.append(message)
        return original_post_message(message)

    with patch.object(source, "post_message", side_effect=record_message):
        yield messages


def find_tree_node(
    parent: TreeNode[tuple[ResourceType, UUID]],
    resource_type: ResourceType,
    resource_id: UUID,
) -> TreeNode[tuple[ResourceType, UUID]] | None:
    """Recursively search through tree to find desired resource if node exists."""

    for node in parent.children:
        if node.data == (resource_type, resource_id):
            return node

        result = find_tree_node(node, resource_type, resource_id)
        if result is not None:
            return result

    return None


def read_tree_nodes(
    tree: Tree[tuple[ResourceType, UUID]],
) -> set[tuple[ResourceType, UUID]]:
    """Return the resource type and ID for every resource in the tree."""
    nodes: set[tuple[ResourceType, UUID]] = set()
    nodes_remaining = [tree.root]

    while nodes_remaining:
        node = nodes_remaining.pop()
        nodes_remaining.extend(node.children)
        if isinstance(node.data, tuple) and len(node.data) == 2:
            nodes.add(node.data)
    return nodes
