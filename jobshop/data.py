"""Instances d'atelier : lecture de l'OR-Library et génération des dates de livraison."""
from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

FAMILIES = ("A", "B", "C")


@dataclass(frozen=True)
class Job:
    name: str
    operations: tuple[tuple[int, int], ...]  # gamme : (machine, durée), dans l'ordre
    due: int
    family: str = "A"  # famille produit (recette), utilisée pour les changements de série

    @property
    def work(self) -> int:
        return sum(duration for _, duration in self.operations)


@dataclass(frozen=True)
class Instance:
    name: str
    n_machines: int
    jobs: tuple[Job, ...]


def read_orlib_routes(path: Path, name: str) -> tuple[int, list[tuple[tuple[int, int], ...]]]:
    """Lit une instance du fichier `jobshop1.txt` (format OR-Library)."""
    lines = Path(path).read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == f"instance {name}")
    i = start + 1
    while True:  # saute le cartouche jusqu'à la ligne "n_commandes n_machines"
        parts = lines[i].split()
        if len(parts) == 2 and all(p.isdigit() for p in parts):
            break
        i += 1
    n_jobs, n_machines = int(parts[0]), int(parts[1])
    routes = []
    for line in lines[i + 1 : i + 1 + n_jobs]:
        values = [int(v) for v in line.split()]
        routes.append(tuple(zip(values[0::2], values[1::2])))
    return n_machines, routes


def make_instance(
    name: str,
    n_machines: int,
    routes: list[tuple[tuple[int, int], ...]],
    seed: int,
    tightness: tuple[float, float] = (1.3, 2.2),
) -> Instance:
    """Ajoute dates de livraison et familles produit.

    Règle « total work content » : date = charge de la commande x coefficient tiré
    uniformément dans `tightness`. Plus le coefficient est bas, plus le délai est tendu.
    """
    rng = random.Random(seed)
    jobs = []
    for index, route in enumerate(routes):
        work = sum(duration for _, duration in route)
        jobs.append(
            Job(
                name=f"C{index + 1}",
                operations=route,
                due=round(work * rng.uniform(*tightness)),
                family=rng.choice(FAMILIES),
            )
        )
    return Instance(name=name, n_machines=n_machines, jobs=tuple(jobs))


def load_orlib(
    path: Path, name: str, seed: int = 0, tightness: tuple[float, float] = (1.3, 2.2)
) -> Instance:
    n_machines, routes = read_orlib_routes(path, name)
    return make_instance(name, n_machines, routes, seed, tightness)


def random_instance(
    seed: int, n_jobs: int = 10, n_machines: int = 5, tightness: tuple[float, float] = (1.3, 2.2)
) -> Instance:
    """Instance aléatoire : chaque commande passe une fois sur chaque machine."""
    rng = random.Random(seed)
    routes = []
    for _ in range(n_jobs):
        machines = rng.sample(range(n_machines), n_machines)
        routes.append(tuple((m, rng.randint(5, 99)) for m in machines))
    return make_instance(f"aleatoire-{seed}", n_machines, routes, seed, tightness)
