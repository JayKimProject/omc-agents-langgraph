"""Organisation: manages the employee roster and per-employee tool registries."""

from __future__ import annotations

from typing import Any

from .models import Employee, Talent


class Organisation:
    def __init__(self, name: str = "OneManCompany") -> None:
        self.name = name
        self.employees: dict[str, Employee] = {}       # id → Employee
        self._name_index: dict[str, str] = {}          # name → id
        self._tools: dict[str, list[Any]] = {}         # emp_id → [BaseTool, ...]

    def hire(self, talent: Talent, tools: list[Any] | None = None) -> Employee:
        emp = Employee(talent=talent)
        self.employees[emp.id] = emp
        self._name_index[talent.name] = emp.id
        self._tools[emp.id] = tools or []
        return emp

    def get_employee(self, name: str) -> Employee | None:
        eid = self._name_index.get(name)
        return self.employees.get(eid) if eid else None

    def get_employee_by_id(self, eid: str) -> Employee | None:
        return self.employees.get(eid)

    def find_by_name(self, name: str) -> Employee | None:
        if name in self._name_index:
            return self.get_employee(name)
        nl = name.lower()
        for emp_name, eid in self._name_index.items():
            if nl in emp_name.lower() or emp_name.lower() in nl:
                return self.employees[eid]
        return None

    def get_tools_for(self, emp: Employee) -> list[Any]:
        return self._tools.get(emp.id, [])

    def roster(self) -> str:
        return "\n".join(f"  {e.name} ({e.role})" for e in self.employees.values())
