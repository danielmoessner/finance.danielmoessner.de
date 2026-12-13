import abc
from collections.abc import Mapping

from pydantic import BaseModel


class Fetcher[T: BaseModel](abc.ABC):
    @abc.abstractmethod
    def fetch_single(self, data: T) -> tuple[bool, str | float]:
        raise NotImplementedError()

    @abc.abstractmethod
    def fetch_multiple(
        self, data: dict[str, T]
    ) -> Mapping[str, tuple[bool, str | float]]:
        raise NotImplementedError()
