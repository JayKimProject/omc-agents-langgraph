"""Core data models: Talent, Employee, Task FSM."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ACCEPTED = "accepted"
    FAILED = "failed"
    FINISHED = "finished"
    CANCELLED = "cancelled"


_VALID: dict[TaskStatus, list[TaskStatus]] = {
    TaskStatus.PENDING:    [TaskStatus.PROCESSING, TaskStatus.CANCELLED],
    TaskStatus.PROCESSING: [TaskStatus.COMPLETED, TaskStatus.FAILED],
    TaskStatus.COMPLETED:  [TaskStatus.ACCEPTED, TaskStatus.FAILED],
    TaskStatus.ACCEPTED:   [TaskStatus.FINISHED],
    TaskStatus.FAILED:     [TaskStatus.PROCESSING, TaskStatus.CANCELLED],
}


@dataclass
class Talent:
    name: str
    role: str
    system_prompt: str
    working_principles: list[str] = field(default_factory=list)

    def system_text(self) -> str:
        parts = [self.system_prompt]
        if self.working_principles:
            parts.append(
                "\n\nWorking Principles:\n"
                + "\n".join(f"- {p}" for p in self.working_principles)
            )
        return "\n".join(parts)


@dataclass
class Employee:
    talent: Talent
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    performance_score: float = 1.0
    task_history: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.talent.name

    @property
    def role(self) -> str:
        return self.talent.role
