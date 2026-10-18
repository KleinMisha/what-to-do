"""Messages sent between widgets"""

from uuid import UUID

from textual.message import Message

from what_to_do.tasks.models import ResourceType


class ResourceSelected(Message):
    def __init__(
        self,
        resource_type: ResourceType,
        resource_id: UUID,
    ) -> None:
        self.resource_type = resource_type
        self.resource_id = resource_id
        super().__init__()
