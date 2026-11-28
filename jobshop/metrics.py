"""Indicateurs et vérification indépendante d'un planning."""
from __future__ import annotations

from .data import Instance
from .schedule import Schedule


def check_feasible(instance: Instance, schedule: Schedule, setup_time: int = 0) -> None:
    """Revérifie toutes les contraintes sans faire confiance au solveur."""
    expected = {(j, k) for j, job in enumerate(instance.jobs) for k in range(len(job.operations))}
    found = {(o.job, o.step): o for o in schedule.operations}
    if set(found) != expected or len(schedule.operations) != len(expected):
        raise ValueError("opérations manquantes ou en double")

    for (j, k), op in found.items():
        machine, duration = instance.jobs[j].operations[k]
        if op.machine != machine or op.end - op.start != duration or op.start < 0:
            raise ValueError(f"opération incohérente : {op}")
        if k and op.start < found[j, k - 1].end:
            raise ValueError(f"gamme non respectée : {op}")

    for m in range(instance.n_machines):
        ordered = schedule.on_machine(m)
        for before, after in zip(ordered, ordered[1:]):
            if after.start < before.end:
                raise ValueError(f"overlap sur la machine {m} : {before} / {after}")
            different = instance.jobs[before.job].family != instance.jobs[after.job].family
            if different and after.start - before.end < setup_time:
                raise ValueError(f"changement de série oublié : {before} / {after}")


def summarize(instance: Instance, schedule: Schedule) -> dict:
    tardiness = [
        max(0, schedule.completion(j) - job.due) for j, job in enumerate(instance.jobs)
    ]
    return {
        "total_tardiness": sum(tardiness),
        "late_orders": sum(t > 0 for t in tardiness),
        "makespan": max(o.end for o in schedule.operations),
    }


def gain_pct(reference: float, optimized: float) -> float:
    """Réduction en % par rapport à la référence."""
    return 0.0 if reference == 0 else round(100.0 * (reference - optimized) / reference, 1)
