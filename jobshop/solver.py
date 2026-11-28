"""Modèle CP-SAT du job shop avec dates de livraison et changements de série."""
from __future__ import annotations

from dataclasses import dataclass

from ortools.sat.python import cp_model

from .data import Instance
from .schedule import Operation, Schedule


@dataclass(frozen=True)
class Result:
    schedule: Schedule
    status: str  # OPTIMAL (prouvé) ou FEASIBLE (meilleure solution trouvée)
    objective: int
    bound: int  # borne inférieure prouvée
    seconds: float


def solve(
    instance: Instance,
    objective: str = "tardiness",
    setup_time: int = 0,
    time_limit: float = 30.0,
    workers: int = 8,
) -> Result:
    """Minimise le retard total (`tardiness`) ou la durée totale (`makespan`).

    En mode retard, une seconde passe raccourcit le makespan sans dégrader le retard.
    """
    if objective not in ("tardiness", "makespan"):
        raise ValueError(f"objectif inconnu : {objective}")

    jobs = instance.jobs
    horizon = sum(job.work for job in jobs) + setup_time * sum(len(j.operations) for j in jobs)
    model = cp_model.CpModel()

    starts, ends = {}, {}
    machine_intervals: list[list] = [[] for _ in range(instance.n_machines)]
    machine_ops: list[list] = [[] for _ in range(instance.n_machines)]

    for j, job in enumerate(jobs):
        for k, (m, duration) in enumerate(job.operations):
            start = model.new_int_var(0, horizon, f"s_{j}_{k}")
            end = model.new_int_var(0, horizon, f"e_{j}_{k}")
            machine_intervals[m].append(
                model.new_interval_var(start, duration, end, f"i_{j}_{k}")
            )
            machine_ops[m].append((j, k))
            starts[j, k], ends[j, k] = start, end
            if k:  # gamme : l'opération k attend la fin de la précédente
                model.add(start >= ends[j, k - 1])

    for m in range(instance.n_machines):
        model.add_no_overlap(machine_intervals[m])
        if not setup_time:
            continue
        # Deux familles différentes sur une même machine : un nettoyage les sépare.
        # La contrainte par paires est exacte car le temps de changement est constant.
        for a, (ja, ka) in enumerate(machine_ops[m]):
            for jb, kb in machine_ops[m][a + 1 :]:
                if jobs[ja].family == jobs[jb].family:
                    continue
                a_first = model.new_bool_var(f"ord_{ja}_{ka}_{jb}_{kb}")
                model.add(starts[jb, kb] >= ends[ja, ka] + setup_time).only_enforce_if(a_first)
                model.add(starts[ja, ka] >= ends[jb, kb] + setup_time).only_enforce_if(~a_first)

    last_ends = [ends[j, len(job.operations) - 1] for j, job in enumerate(jobs)]
    makespan = model.new_int_var(0, horizon, "makespan")
    model.add_max_equality(makespan, last_ends)
    tardiness = []
    for j, job in enumerate(jobs):
        late = model.new_int_var(0, horizon, f"t_{j}")
        model.add_max_equality(late, [0, last_ends[j] - job.due])
        tardiness.append(late)

    main = sum(tardiness) if objective == "tardiness" else makespan
    model.minimize(main)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = workers
    solver.parameters.random_seed = 42
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"aucune solution : {solver.status_name(status)}")

    status_name = solver.status_name(status)
    best = int(round(solver.objective_value))
    bound = int(round(solver.best_objective_bound))
    seconds = solver.wall_time
    values = {key: (solver.value(starts[key]), solver.value(ends[key])) for key in starts}

    if objective == "tardiness":
        for key in starts:
            model.add_hint(starts[key], values[key][0])
        model.add(sum(tardiness) <= best)
        model.minimize(makespan)
        solver.parameters.max_time_in_seconds = min(time_limit, 10.0)
        if solver.solve(model) in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            values = {k: (solver.value(starts[k]), solver.value(ends[k])) for k in starts}
        seconds += solver.wall_time

    operations = tuple(
        Operation(j, k, jobs[j].operations[k][0], s, e) for (j, k), (s, e) in values.items()
    )
    return Result(Schedule(operations), status_name, best, bound, seconds)
