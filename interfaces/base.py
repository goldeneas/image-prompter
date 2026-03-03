from abc import ABC, abstractmethod
from typing import Any

class BaseInterface(ABC):
    @abstractmethod
    def start(self):
        """Starts the interface."""
        pass

    @abstractmethod
    def send_notification(self, user_id: Any, message: str, files: list = None):
        """Sends a notification to a specific user with optional files."""
        pass

    @abstractmethod
    def handle_user_input(self, user_id: Any, input_data: Any):
        """Handles user interactions."""
        pass
