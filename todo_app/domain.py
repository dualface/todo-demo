from dataclasses import dataclass


@dataclass(frozen=True)
class Todo:
    id: int
    title: str
    done: bool


class ValidationError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(Exception):
    pass
