# Job Shop Scheduler: sequencing a workshop to deliver on time

[Français](README.md) | **English** | [日本語](README.ja.md)

**Total tardiness cut by 78% compared with "first come, first served"** on the classic `la01`
instance (10 orders, 5 machines): 1,149 → 252, proven optimal within seconds,
with 3 late orders instead of 6.

![Application (user interface in French)](docs/capture.png)

## The problem

Each order follows its routing (a sequence of operations on given machines) and has a promised
delivery date. A machine processes one operation at a time. In which order should operations be
started to accumulate the least lateness?

Option: a **changeover time** (cleaning, setup) when two product families follow each other on a
machine.

## The model in 5 lines

```
min  Σⱼ Tⱼ                                      total tardiness
s.t. Sⱼ,ₖ₊₁ ≥ Sⱼ,ₖ + pⱼ,ₖ                         routing: operations in order
     NoOverlap({[Sⱼ,ₖ , Sⱼ,ₖ + pⱼ,ₖ] : machine m}) one operation at a time per machine
     different families on m ⇒ gap ≥ s           changeover
     Tⱼ = max(0, Cⱼ − dⱼ)                         tardiness of order j
```

Solved with OR-Tools CP-SAT (interval variables). A second pass shortens the makespan without
worsening tardiness.

## Results

The gain is measured on 50 workshops (`la01` to `la05`, 10 sets of due dates each), without and
with cleaning. The second baseline, "earliest due date first", is harder to beat than
"first come, first served".

| | No changeover | With changeover (20) |
|---|---|---|
| Mean tardiness, first come first served | 1,510 | 2,355 |
| Mean tardiness, earliest due date | 736 | 1,493 |
| **Mean tardiness, CP-SAT** | **367** | **794** |
| **Median reduction vs first come first served** | **77%** (min 49, max 99) | **67%** (min 42, max 81) |
| Median reduction vs earliest due date | 51% | 48% |
| Proven optimal (20 s limit + makespan pass) | 34 / 50 | 7 / 50 |
| Mean makespan: first come first served → CP-SAT | 732 → 753 (+3%) | 853 → 837 (−2%) |

When optimality is not proven within the limit, the schedule is still feasible and verified:
the reported gain is a lower bound.

**Model check:** in makespan mode it finds the published optimal value for `la01` (666), and a
checker independent from the solver re-verifies every schedule (routings, overlaps, cleanings).

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate       # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
pytest                       # tests, about 1 min
python scripts/benchmark.py  # reproduces the table (30 to 40 min)
```

Annotated notebook (in French): [notebooks/analyse.ipynb](notebooks/analyse.ipynb).
The application's user interface is in French.

## Data

Lawrence instances `la01` to `la05` from the
[OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/jobshopinfo.html) (J. E. Beasley).
They have no due dates or product families: both are generated with a fixed seed
(due date = order workload × a factor drawn between 1.3 and 2.2).

## Industrial applications

| Sector | The same model for |
|---|---|
| Food industry | production planning with cleaning between recipes |
| Rail | assembly line scheduling, maintenance slots |
| Automotive | multi-station shop scheduling (line sequencing needs other constraints) |

## Limitations

- Durations are known in advance; no breakdowns or uncertainty.
- All orders are available at the start.
- No staff or tooling constraints.
- Beyond a few dozen orders, one would have to accept solutions not proven optimal.

## Layout

```
jobshop/     data, priority rules, CP-SAT model, checker, Gantt
app.py       Streamlit application
scripts/     benchmark
notebooks/   step-by-step analysis
tests/       tests
data/        OR-Library instances
docs/        screenshot and detailed results (CSV)
```
