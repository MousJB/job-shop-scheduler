from pathlib import Path

import pytest

from jobshop.baseline import dispatch
from jobshop.data import Instance, Job, load_orlib
from jobshop.metrics import check_feasible, gain_pct, summarize
from jobshop.schedule import Operation, Schedule
from jobshop.solver import solve

DATA = Path(__file__).resolve().parents[1] / "data" / "jobshop1.txt"


def two_jobs_one_machine():
    """J1: long and not urgent, J2: short and urgent. FCFS runs J1 first."""
    return Instance(
        name="tiny",
        n_machines=1,
        jobs=(
            Job("J1", ((0, 10),), due=100, family="A"),
            Job("J2", ((0, 2),), due=2, family="B"),
        ),
    )


def test_la01_has_10_orders_and_5_machines():
    inst = load_orlib(DATA, "la01", seed=0)
    assert len(inst.jobs) == 10
    assert inst.n_machines == 5
    assert all(len(j.operations) == 5 for j in inst.jobs)
    assert inst.jobs[0].operations[0] == (1, 21)


def test_due_dates_are_reproducible():
    assert load_orlib(DATA, "la01", seed=3) == load_orlib(DATA, "la01", seed=3)
    assert load_orlib(DATA, "la01", seed=3) != load_orlib(DATA, "la01", seed=4)


def test_fcfs_serves_in_arrival_order():
    s = dispatch(two_jobs_one_machine(), "fcfs")
    assert [(o.job, o.start, o.end) for o in s.operations] == [(0, 0, 10), (1, 10, 12)]
    assert summarize(two_jobs_one_machine(), s)["total_tardiness"] == 10


def test_solver_puts_urgent_order_first():
    inst = two_jobs_one_machine()
    s = solve(inst).schedule
    assert summarize(inst, s)["total_tardiness"] == 0


def test_changeover_is_respected_between_families():
    inst = two_jobs_one_machine()
    result = solve(inst, setup_time=5)
    check_feasible(inst, result.schedule, setup_time=5)
    first, second = sorted(result.schedule.operations, key=lambda o: o.start)
    assert second.start - first.end >= 5
    fcfs = dispatch(inst, "fcfs", setup_time=5)
    check_feasible(inst, fcfs, setup_time=5)


def test_check_feasible_rejects_overlap():
    inst = two_jobs_one_machine()
    bad = Schedule((Operation(0, 0, 0, 0, 10), Operation(1, 0, 0, 5, 7)))
    with pytest.raises(ValueError, match="overlap"):
        check_feasible(inst, bad)


def test_model_reaches_published_optimal_makespan_on_la01():
    inst = load_orlib(DATA, "la01", seed=0)
    result = solve(inst, objective="makespan", time_limit=60)
    check_feasible(inst, result.schedule)
    assert summarize(inst, result.schedule)["makespan"] == 666


@pytest.mark.parametrize("rule", ["fcfs", "edd"])
@pytest.mark.parametrize("setup_time", [0, 20])
def test_solver_never_worse_than_dispatch_rules(rule, setup_time):
    inst = load_orlib(DATA, "la02", seed=1)
    naive = dispatch(inst, rule, setup_time=setup_time)
    check_feasible(inst, naive, setup_time=setup_time)
    best = solve(inst, setup_time=setup_time, time_limit=20)
    check_feasible(inst, best.schedule, setup_time=setup_time)
    assert (
        summarize(inst, best.schedule)["total_tardiness"]
        <= summarize(inst, naive)["total_tardiness"]
    )


def test_gain_pct():
    assert gain_pct(200, 50) == 75.0
    assert gain_pct(0, 0) == 0.0
