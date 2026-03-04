from abc import ABC, abstractmethod
from typing import Dict, Any, List
import re
import os

from dataclasses import dataclass, field

@dataclass
class InstancerConfig:
    max_hourly_rate: float
    max_rate_per_tb: float
    gpu_name: str
    disk_size: float
    image: str = ""
    on_start: List[str] = field(default_factory=list)

class BaseInstancer(ABC):
    @abstractmethod
    def provision(self, config: InstancerConfig) -> Dict[str, Any]:
        """Provisions a new instance based on the provided configuration."""
        pass

    @abstractmethod
    def destroy(self, instance_id: str) -> bool:
        """Destroys an instance by its ID."""
        pass

    @abstractmethod
    def get_status(self, instance_id: str) -> Dict[str, Any]:
        """Gets the status of an instance."""
        pass

    def substitute_env_vars(self, s: str) -> str:
        return re.sub(
            r'\{ENV:(\w+)\}',
            lambda m: os.environ.get(m.group(1), m.group(0)),
            s
        )

class BaseGenerator(ABC):
    @abstractmethod
    def generate(self, prompt_job: Dict[str, Any]) -> List[str]:
        """Generates images based on the prompt job and returns a list of image paths."""
        pass

    @abstractmethod
    def is_ready(self) -> bool:
        """Checks if the generator is ready to accept jobs."""
        pass
