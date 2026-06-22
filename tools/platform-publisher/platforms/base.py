"""平台发布器基类"""
from abc import ABC, abstractmethod


class PlatformPublisher(ABC):
    name: str = ""

    @abstractmethod
    def is_authenticated(self) -> bool:
        ...

    @abstractmethod
    def publish(self, title: str, content: str, tags: list[str] | None = None) -> dict:
        ...
