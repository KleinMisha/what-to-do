# TUI implementation plan

## 1. Setup and boundary conditions

- [x] Install `textual` as a project dependency.
- [ ] Add any required Textual test/development dependencies.
- [x] Register `what-to-tui` as a separate project entry point in `pyproject.toml`.
- [x] Create the `tui/` package and its entry point.
- [x] Create `tui/helpers.py` with `get_tui_client()`.

## 2. Basic main application — `WhatToDoApp`

- [x] Create `tui/app.py`.
- [x] Define `WhatToDoApp(App[None])`.
- [x] Use `get_tui_client()` directly inside panels and resource widgets.
- [x] Open a client context for each operation and close it when finished.
- [x] Let `get_tui_client()` resolve the configured local or remote client.
- [x] Avoid injecting or retaining long-lived clients unless a concrete need arises.
- [x] Add a class variable for keyboard shortcuts; leave it empty initially.
- [x] Set up `compose()` with the two-panel horizontal layout:
  - `ResourceTreePanel` on the left.
  - `ResourceDetailsPanel` on the right.
- [x] Add the basic TUI entry point.
- [x] Add a `__main__` block if appropriate.
- [x] Run the application manually to verify startup and layout.
- [x] Add a minimal application startup test.

## 3. Shared messages — `tui/messages.py`

- [x] Create `tui/messages.py`.
- [x] Define `ResourceSelected`, containing:
  - `resource_type: ResourceType`
  - `resource_id: UUID`
- [x] Define `ResourceCreated`, containing the created resource's type and ID.
- [x] Define `ResourceDeleted`, containing the deleted resource's type and ID.

## 4. Resource tree — `ResourceTreePanel`

### Implementation — `tui/widgets/resource_tree.py`

- [x] Create `tui/widgets/resource_tree.py`.
- [x] Define `ResourceTreePanel`.
- [x] Use Textual's built-in `Tree` directly.
- [x] Define the node-data type used to identify resources, such as `tuple[ResourceType, UUID]`.
- [x] Load groups through `GroupClient`.
- [x] Load each group's projects through `GroupClient`.
- [x] Build the group/project/task hierarchy.
- [x] Handle an empty tree.
- [x] Handle relevant client/domain errors.
- [x] Add `refresh_tree()` to reload the hierarchy.
- [x] Handle tree selection events.
- [x] Emit `ResourceSelected` when the user selects a resource.
- [x] Verify keyboard navigation with `↑`/`↓`.
- [x] Run the application manually to verify the populated tree.

### Tests — `tests/tui/test_resource_tree.py`

- [x] Test that groups are displayed.
- [x] Test that projects appear under their correct groups.
- [x] Test that tasks appear in their correct locations, if included.
- [x] Test that node data contains the correct resource type and ID.
- [x] Test that selecting a group emits `ResourceSelected` with the correct values.
- [x] Test that selecting a project emits `ResourceSelected` with the correct values.
- [x] Test task selection if tasks are included.
- [x] Test that `refresh_tree()` reflects changes in the underlying data.
- [x] Test empty-tree behavior.
- [x] Test relevant loading and client errors.
- [x] Use Textual's `run_test()` and `Pilot` for interaction tests.

## 5. Resource details panel — `ResourceDetailsPanel`

### Implementation — `tui/widgets/resource_details.py`

- [x] Create `tui/widgets/resource_details.py`.
- [x] Define `ResourceDetailsPanel`.
- [x] Track the currently mounted detail widget using `active_resource`.
- [x] Implement `set_resource(resource_type, resource_id)`.
- [x] Dispatch to the appropriate widget:
  - `TaskView`
  - `ProjectView`
  - `GroupView`
- [x] Remove the previous detail widget when the selection changes.
- [x] Mount the newly selected widget.
- [x] Ensure a newly selected resource starts in read mode.
- [x] Implement `switch_mode("read")` and `switch_mode("edit")`.
- [x] Delegate mode switching to the active detail widget.
- [x] Handle the no-selection state.
- [x] Handle loading and mounting errors without leaving stale details visible.


### Tests — `tests/tui/test_resource_details.py`

- [x] Test that selecting a task mounts `TaskView`.
- [x] Test that selecting a project mounts `ProjectView`.
- [x] Test that selecting a group mounts `GroupView`.
- [x] Test that changing selection removes the previous widget.
- [x] Test that only one detail widget is mounted at a time.
- [x] Test that the correct resource ID is passed to the widget.
- [x] Test that a newly selected resource starts in read mode.
- [x] Test that `switch_mode("edit")` delegates to the active widget.
- [x] Test that `switch_mode("read")` delegates to the active widget.


## 6. Resource-specific details — `tui/widgets/`

Each resource-specific widget owns its fields, resource loading, and read/edit behavior. Fields are yielded once and become editable or read-only depending on the current mode.

### 6.1 Task details — `tui/widgets/task_detail.py`

- [x] Create `tui/widgets/task_view.py`.
- [x] Define `TaskView`.
- [x] Accept an optional task ID:
  - Existing ID: load an existing task.
  - [x] No ID: prepare to create a task.
- [x] Load an existing task through `get_tui_client(ResourceType.TASKS)`.
- [x] Yield task fields once in `compose()`.
- [x] Populate fields after loading.
- [x] Start existing tasks in read mode.
- [x] Start newly created tasks in edit mode.
- [x] Implement `enter_edit_mode()`.
- [x] Implement `enter_read_mode()`.
- [x] Toggle field `read_only` properties rather than recreating the form.
- [x] Preserve original values when editing so cancellation can restore them.
- [x] Validate user input.
- [x] Implement saving through the task client.
- [x] Emit `ResourceCreated` after successful creation.
- [x] Emit an update notification after successful modification if other UI components need to react.
- [x] Implement deletion through the task client.
- [x] Emit `ResourceDeleted` after successful deletion.
- [x] Handle validation, loading, saving, and deletion errors.

### 6.2 Project details — `tui/widgets/project_detail.py`

- [x] Create `tui/widgets/project_detail.py`.
- [x] Define `ProjectView`.

### 6.3 Group details — `tui/widgets/group_detail.py`

- [x] Create `tui/widgets/group_detail.py`.
- [x] Define `GroupView`.


### Tests for resource-specific widgets

- [x] Test loading and displaying existing resources.
- [x] Test that existing resources start in read mode.
- [x] Test that new resources start in edit mode.
- [x] Test that fields become editable in edit mode.
- [x] Test that fields become read-only in read mode.
- [x] Test that cancelling restores original field values.
- [x] Test saving valid changes.
- [x] Test that invalid input isn't persisted.
- [x] Test successful creation and emitted messages.
- [x] Test successful deletion and emitted messages.


## 7. Resource creation modal

- [ ] Implement `CreateResourceScreen` with a dropdown for Group, Project, and Task.
- [ ] Bind `n` to open the modal.
- [ ] Dismiss the modal when the user selects a resource type.
- [ ] Return the selected `ResourceType` to `WhatToDoApp`.
- [ ] Generate a new UUID in `WhatToDoApp`.
- [ ] Send `CreateResource` with the resource type and UUID.
- [ ] Reuse the existing `CreationCancelled` flow to discard a new resource.

## 8. Connect panels and application

### Signal handling — `WhatToDoApp`

- [ ] Handle `ResourceSelected`.
  - Forward resource type and ID to `ResourceDetailsPanel`.
  - Ensure selection opens the resource in read mode.
- [ ] Handle `CreateResource`.
  - Open the selected resource type in edit mode.
- [ ] Handle `ResourceSaved`.
  - Return `ResourceDetailsPanel` to read mode.
  - Refresh `ResourceTreePanel`.
  - Select the saved resource and display it in read mode.
- [ ] Handle `ResourceDeleted`.
  - Refresh the tree.
  - Select an appropriate fallback resource, or clear the details panel if none remain.
- [ ] Handle `CreationCancelled`.
  - Clear the details panel.
- [ ] Ensure panels communicate through messages rather than directly manipulating each other's internals.

### Keyboard bindings and actions

- [ ] Add application actions for navigation, creation, editing, saving, cancelling, and deletion.
- [ ] Bind appropriate keyboard shortcuts.
- [ ] Ensure shortcuts and command-palette actions use the same application actions.
- [ ] Integrate Textual's command palette.

### Integration tests — `tests/integration/tui/test_app.py`

- [ ] Test resource selection and detail-panel updates for each resource type.
- [ ] Test keyboard navigation and mode switching.
- [ ] Test creation, saving, and cancellation.
- [ ] Test tree refresh and selection after creation or updates.
- [ ] Test deletion and fallback selection.
- [ ] Test empty states and error handling.
- [ ] Test command-palette actions and keyboard shortcuts.
- [ ] Focus on observable behavior rather than Textual internals.


## 9. CSS and responsive layout

- [ ] Create `tui/styles/app.tcss`.
- [ ] Set appropriate widths for the tree and details panels.
- [ ] Style focus, selection, borders, spacing, and typography.


## 10. Makefile and installation

- [ ] Add `install-tui-local`.
- [ ] Install/update the application through the existing installation mechanism.
- [ ] Configure the local client if necessary.
- [ ] Ensure the database/data directory is created on first use.
- [ ] Launch the TUI through `what-to-tui`.
- [ ] Add installation status messages consistent with the CLI.
- [ ] Decide whether a separate TUI uninstall target is needed.
- [ ] If needed, remove TUI configuration while preserving the user's database.