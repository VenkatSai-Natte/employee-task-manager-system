from dataclasses import dataclass
from enum import Enum

@dataclass
class Employee:
    id: int
    name: str
    email: str
    role: str


class TaskPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TaskStatus(Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


@dataclass
class Task:
    id : int
    title : str
    description : str
    assigned_employee_id : int
    priority : TaskPriority
    status : TaskStatus