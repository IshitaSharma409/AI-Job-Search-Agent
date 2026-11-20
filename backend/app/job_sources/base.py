"""Base abstract class for all job source connectors."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseJobConnector(ABC):
    """Abstract interface that every job feed connector must implement."""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def search(
        self,
        query: str,
        location: str = "India",
        work_arrangement: str = None,
        limit: int = 30,
    ) -> List[Dict[str, Any]]:
        """Fetch and normalize job listings from this provider."""
        pass
