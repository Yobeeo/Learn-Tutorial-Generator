"""平台发布器基类"""
from abc import ABC, abstractmethod
from pathlib import Path


class PlatformPublisher(ABC):
    name: str = ""

    def __init__(self, cookies_dir: Path | None = None):
        self.cookies_dir = cookies_dir or Path(__file__).resolve().parent.parent / ".cookies"

    @abstractmethod
    def is_authenticated(self) -> bool:
        ...

    @abstractmethod
    def login(self) -> bool:
        ...

    @abstractmethod
    def publish(self, title: str, content: str, tags: list[str] | None = None) -> dict:
        ...
