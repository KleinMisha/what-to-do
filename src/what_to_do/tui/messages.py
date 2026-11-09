"""Messages sent between widgets"""

from uuid import UUID

from textual.message import Message

from what_to_do.tasks.models import ResourceType


class ResourceMessage(Message):
    def __init__(
        self,
        resource_type: ResourceType,
        resource_id: UUID,
    ) -> None:
        self.resource_type = resource_type
        self.resource_id = resource_id
        super().__init__()


class ResourceSelected(ResourceMessage):
    pass


class ResourceSaved(ResourceMessage):
    pass


class ResourceDeleted(ResourceMessage):
    pass


class CreateResource(ResourceMessage):
    pass


class CreationCancelled(Message):
    pass


class MoveModeChanged(Message):
    def __init__(self, active: bool) -> None:
        self.active = active
        super().__init__()
