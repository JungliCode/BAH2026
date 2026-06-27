import abc
from typing import Any

class BaseService(abc.ABC):
    """
    Abstract base class for all E2E pipeline services.
    Enforces a consistent lifecycle of initialization, execution, and teardown.
    """
    
    @abc.abstractmethod
    def initialize(self) -> None:
        """
        Setup logic that should only be executed once.
        E.g. Loading ML models into GPU memory, compiling functions.
        """
        pass
        
    @abc.abstractmethod
    def run(self, *args, **kwargs) -> Any:
        """
        Execute the core business logic of the service.
        """
        pass
        
    @abc.abstractmethod
    def shutdown(self) -> None:
        """
        Cleanup logic to release resources safely.
        """
        pass
