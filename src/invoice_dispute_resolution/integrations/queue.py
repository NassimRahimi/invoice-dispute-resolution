from typing import Protocol


class EventPublisher(Protocol):
    def publish(self, topic: str, payload: dict) -> None: ...


class LocalNoopPublisher:
    def publish(self, topic: str, payload: dict) -> None:
        return None
