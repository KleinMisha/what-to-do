from typing import cast
from uuid import UUID

from rich.text import Text
from textual.app import App, ComposeResult
from textual.events import Mount
from textual.widgets import Static, Tree
from textual.widgets.tree import TreeNode

from what_to_do.client.group_clients import GroupClient
from what_to_do.client.project_clients import ProjectClient
from what_to_do.client.task_clients import TaskClient
from what_to_do.core.exceptions import InvalidAssignmentError
from what_to_do.tasks.models import ResourceType
from what_to_do.tui.helpers import get_tui_client
from what_to_do.tui.messages import MoveModeChanged, ResourceSelected

type ResourceNode = tuple[ResourceType, UUID]


class ResourceTreePanel(Static):
    """Display all existing resources (Task, Project, Group) in a Tree widget."""

    def __init__(self) -> None:
        super().__init__()

        # Configure Tree widget (builtin from Textual)
        self.resource_tree: Tree[ResourceNode] = Tree("", id="resource-tree")
        self.resource_tree.show_root = False

        # display when no groups are available
        self.empty_tree_message = Static("No groups available. Hence, no tasks yet.")

        # hold state to know if and what resource is moving (being reassigned)
        # start with move mode switched off.
        self._moving_resource: ResourceNode | None = None
        self._highlighted_node: TreeNode[ResourceNode] | None = None
        self._original_label: Text | str | None = None

    def compose(self) -> ComposeResult:
        yield self.empty_tree_message
        yield self.resource_tree

    def on_mount(self, event: Mount) -> None:
        super()._on_mount(event)
        self.refresh_tree()

    def refresh_tree(self) -> None:
        """Reload the tree"""
        self.resource_tree.clear()
        self.build_tree()

    def refresh_tree_and_select_resource(self, selection: ResourceNode) -> None:
        """Restore tree state to display expanded tree and show selection in-focus."""

        # Determine expanded nodes before refresh (old state)
        expanded_nodes = self._find_expanded_nodes()

        # refresh and restore the expansion state
        self.refresh_tree()
        self._restore_expansion_state(expanded_nodes)

        # check that node exists in tree
        node = self._find_tree_node(
            start_from=self.resource_tree.root, target_resource=selection
        )

        if node is not None:
            # expand parents so selection becomes visible
            parent = node.parent
            while parent is not None:
                parent.expand()
                parent = parent.parent

            # select the desired node
            self.resource_tree.select_node(node)
            self.resource_tree.move_cursor(node)

    def build_tree(self) -> None:
        """Populate the tree view"""

        with get_tui_client(ResourceType.GROUPS) as client:
            assert isinstance(client, GroupClient)

            # outer level: groups
            groups = client.get_all()
            if not groups:
                self.empty_tree_message.display = True
                self.resource_tree.display = False
                return

            self.empty_tree_message.display = False
            self.resource_tree.display = True

            for group in client.get_all():
                group_node = self.resource_tree.root.add(
                    label=group.name,
                    data=(ResourceType.GROUPS, group.id),
                )

                # show projects below group
                for project in client.list_projects(group.id):
                    project_node = group_node.add(
                        label=project.name,
                        data=(ResourceType.PROJECTS, project.id),
                    )

                    # show tasks below project
                    with get_tui_client(ResourceType.PROJECTS) as proj_client:
                        assert isinstance(proj_client, ProjectClient)
                        for task in proj_client.list_tasks(project.id):
                            project_node.add_leaf(
                                label=task.title, data=(ResourceType.TASKS, task.id)
                            )

                # show remaining tasks (assigned to only a group)
                for task in client.list_tasks(group.id):
                    if task.project_id is None:
                        group_node.add_leaf(
                            label=task.title, data=(ResourceType.TASKS, task.id)
                        )

    def on_tree_node_selected(self, event: Tree.NodeSelected[ResourceNode]) -> None:
        """Post a message with node information to message upon selection."""

        # Guard against sending messages when moving a resource
        if self._moving_resource is not None:
            return

        selected_node = event.node.data
        if selected_node is None:
            return
        resource_type, resource_id = selected_node
        self.post_message(
            ResourceSelected(resource_type=resource_type, resource_id=resource_id)
        )

    def set_move_mode(self, enabled: bool) -> None:
        """Set mode mode on / off"""
        if enabled:
            self.select_resource_to_move()
        else:
            self.complete_move()

    def select_resource_to_move(self) -> None:
        """Start move: selecting the resource"""

        # No-op if you are already moving another resource
        if self._moving_resource is not None:
            return

        # No-op if no resource is selected (empty tree)
        selected_node = self.resource_tree.cursor_node
        if (selected_node is None) or (selected_node.data is None):
            return

        # No-op if a group is in focus
        resource_type, resource_id = selected_node.data
        if resource_type is ResourceType.GROUPS:
            self.log(f"Cannot move this resource: {resource_id} is a group.")
            return

        self._moving_resource = selected_node.data
        self._highlight_moving_node(selected_node)
        self.post_message(MoveModeChanged(active=True))

    def complete_move(self) -> None:
        """Complete move: selecting the target location."""

        # No-op when not moving a resource:
        if self._moving_resource is None:
            return

        new_assignment = self.resource_tree.cursor_node
        new_sibling_or_parent_resource = new_assignment.data if new_assignment else None
        if new_sibling_or_parent_resource is None:
            return

        try:
            self._move_resource(self._moving_resource, new_sibling_or_parent_resource)
        except InvalidAssignmentError as e:
            self.app: App[None]
            self.app.notify(
                message=f"{type(e).__name__} : {e!s}",
                title="Cannot move resource",
                severity="error",
                timeout=5,
            )
            return
        self._restore_original_label()
        self.refresh_tree_and_select_resource(self._moving_resource)
        self._moving_resource = None
        self.post_message(MoveModeChanged(active=False))

    def cancel_move_resource(self) -> None:
        """Cancel ongoing resource move"""
        if self._moving_resource is None:
            return
        self._restore_original_label()
        self._moving_resource = None
        self.post_message(MoveModeChanged(active=False))

    def _move_resource(self, source: ResourceNode, target: ResourceNode) -> None:
        """Perform the move operation(s)

        Moving operation depends on the type of resource being moved.
        (the resolved parent ids refer to the type of resource when the second "move" command is given.)
        """

        group_id, project_id = self._resolve_parent_ids(target)
        resource_type, resource_id = source
        match resource_type:
            case ResourceType.TASKS:
                with get_tui_client(ResourceType.TASKS) as client:
                    client = cast(TaskClient, client)
                    client.assign(
                        task_id=resource_id,
                        project_id=project_id,
                        group_id=group_id,
                    )

            case ResourceType.PROJECTS:
                with get_tui_client(ResourceType.PROJECTS) as client:
                    client = cast(ProjectClient, client)
                    client.assign(project_id=resource_id, group_id=group_id)

            case ResourceType.GROUPS:
                self.log(f"Cannot move a group: {resource_id}")
                return

    def _resolve_parent_ids(self, node: ResourceNode) -> tuple[UUID, UUID | None]:
        """Determine where to assign the resource to.

        If you press "move" when selecting a:
        - Group: This is the new parent
        - Project: This is the new parent
        - Task: This is a new sibling
        """
        resource_type, resource_id = node

        match resource_type:
            case ResourceType.TASKS:
                with get_tui_client(ResourceType.TASKS) as client:
                    client = cast(TaskClient, client)
                    task = client.get(resource_id)
                    return task.group_id, task.project_id

            case ResourceType.PROJECTS:
                with get_tui_client(ResourceType.PROJECTS) as client:
                    client = cast(ProjectClient, client)
                    project = client.get(resource_id)
                    return project.group_id, project.id

            case ResourceType.GROUPS:
                return resource_id, None

    def _highlight_moving_node(self, node: TreeNode[ResourceNode]) -> None:
        """format the selected node while moving it"""
        self._highlighted_node = node
        self._original_label = node.label

        label = Text(str(node.label))
        label.stylize("bold yellow on dark_blue")  # TODO: Adjust later!
        node.label = label

    def _restore_original_label(self) -> None:
        """Restore the formatting back to the original when move is done / cancelled"""
        if (self._highlighted_node is None) or (self._original_label is None):
            return
        self._highlighted_node.label = self._original_label
        self._highlighted_node = None
        self._original_label = None

    def _find_tree_node(
        self,
        start_from: TreeNode[ResourceNode],
        target_resource: ResourceNode,
    ) -> TreeNode[ResourceNode] | None:
        """Recursively search through the tree to find a particular resource."""
        if start_from.data == target_resource:
            return start_from

        for child in start_from.children:
            result = self._find_tree_node(child, target_resource)
            if result is not None:
                return result

        return None

    def _restore_expansion_state(self, expanded_nodes: set[ResourceNode]) -> None:
        """Restore the expanded state of all nodes in the tree."""

        # Expand the node if it exists in the new / current state
        for resource in expanded_nodes:
            node = self._find_tree_node(
                start_from=self.resource_tree.root,
                target_resource=resource,
            )
            if node is not None:
                node.expand()

    def _find_expanded_nodes(self) -> set[ResourceNode]:
        """Collects all expanded nodes"""
        expanded_nodes: set[ResourceNode] = set()
        self._collect_expanded_nodes(
            starting_node=self.resource_tree.root,
            expanded_nodes=expanded_nodes,
        )
        return expanded_nodes

    def _collect_expanded_nodes(
        self,
        starting_node: TreeNode[ResourceNode],
        expanded_nodes: set[ResourceNode],
    ) -> None:
        """Recursively collect nodes that are expanded."""

        if starting_node.data is not None and starting_node.is_expanded:
            expanded_nodes.add(starting_node.data)

        for child in starting_node.children:
            self._collect_expanded_nodes(
                starting_node=child,
                expanded_nodes=expanded_nodes,
            )
