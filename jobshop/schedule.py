"""Représentation d'un planning."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Operation:
    job: int  # index de la commande
    step: int  # rang dans la gamme
    machine: int
    start: int
    end: int


@dataclass(frozen=True)
class Schedule:
    operations: tuple[Operation, ...]

    def on_machine(self, machine: int) -> list[Operation]:
        return sorted((o for o in self.operations if o.machine == machine), key=lambda o: o.start)

    def completion(self, job: int) -> int:
        return max(o.end for o in self.operations if o.job == job)
