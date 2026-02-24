from abc import ABC, abstractmethod
from typing import List, Optional, TypeVar, Generic
from pydantic import BaseModel

T = TypeVar('T')
CreateSchema = TypeVar('CreateSchema', bound=BaseModel)
UpdateSchema = TypeVar('UpdateSchema', bound=BaseModel)


class BaseRepository(ABC, Generic[T, CreateSchema, UpdateSchema]):

    @abstractmethod
    def get(self, id: int) -> Optional[T]:
        pass

    @abstractmethod
    def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        pass

    @abstractmethod
    def create(self, obj_in: CreateSchema) -> T:
        pass

    @abstractmethod
    def update(self, id: int, obj_in: UpdateSchema) -> Optional[T]:
        pass

    @abstractmethod
    def delete(self, id: int) -> bool:
        pass