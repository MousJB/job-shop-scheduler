"""Règles de priorité : ce que fait un atelier sans optimisation."""
from __future__ import annotations

from .data import Instance
from .schedule import Operation, Schedule

RULES = {
    "fcfs": "Premier arrivé, premier servi",
    "edd": "Date de livraison la plus proche d'abord",
}


def dispatch(instance: Instance, rule: str = "fcfs", setup_time: int = 0) -> Schedule:
    """Simule l'atelier : dès qu'une machine peut démarrer, elle choisit dans sa file.

    fcfs : l'opération arrivée la première dans la file (à égalité, le n° de commande).
    edd  : la commande dont la date de livraison est la plus proche.
    """
    if rule not in RULES:
        raise ValueError(f"règle inconnue : {rule}")

    jobs = instance.jobs
    next_step = [0] * len(jobs)
    job_ready = [0] * len(jobs)
    machine_free = [0] * instance.n_machines
    machine_family: list[str | None] = [None] * instance.n_machines
    done: list[Operation] = []

    def earliest_start(j: int) -> int:
        m = jobs[j].operations[next_step[j]][0]
        changeover = setup_time if machine_family[m] not in (None, jobs[j].family) else 0
        return max(job_ready[j], machine_free[m] + changeover)

    total = sum(len(job.operations) for job in jobs)
    while len(done) < total:
        pending = [j for j in range(len(jobs)) if next_step[j] < len(jobs[j].operations)]
        first = min(
            pending, key=lambda j: (earliest_start(j), jobs[j].operations[next_step[j]][0])
        )
        t = earliest_start(first)
        m = jobs[first].operations[next_step[first]][0]
        queue = [
            j for j in pending
            if jobs[j].operations[next_step[j]][0] == m and job_ready[j] <= t
        ]
        if rule == "fcfs":
            chosen = min(queue, key=lambda j: (job_ready[j], j))
        else:
            chosen = min(queue, key=lambda j: (jobs[j].due, j))

        duration = jobs[chosen].operations[next_step[chosen]][1]
        start = earliest_start(chosen)
        done.append(Operation(chosen, next_step[chosen], m, start, start + duration))
        job_ready[chosen] = machine_free[m] = start + duration
        machine_family[m] = jobs[chosen].family
        next_step[chosen] += 1

    return Schedule(tuple(done))
