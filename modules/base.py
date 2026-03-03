from abc import ABC, abstractmethod
from typing import Dict, Any, List

class BaseInstancer(ABC):
    @abstractmethod
    def provision(self, max_hourly_rate: float, max_rate_per_tb: float, gpu_name: str, image: str = None) -> Dict[str, Any]:
        """Provisions a new instance and returns its connection details."""
        pass


    @abstractmethod
    def destroy(self, instance_id: str) -> bool:
        """Destroys an instance by its ID."""
        pass

    @abstractmethod
    def cloud_copy(self, instance_id: str, source_path: str, dest_path: str, connection: str = None) -> bool:
        """Copies data to the instance."""
        pass

    @abstractmethod
    def get_status(self, instance_id: str) -> Dict[str, Any]:
        """Gets the status of an instance."""
        pass

class BaseGenerator(ABC):
    @abstractmethod
    def generate(self, prompt_job: Dict[str, Any]) -> List[str]:
        """Generates images based on the prompt job and returns a list of image paths."""
        pass

    @abstractmethod
    def is_ready(self) -> bool:
        """Checks if the generator is ready to accept jobs."""
        pass
