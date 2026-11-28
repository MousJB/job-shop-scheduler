# Job Shop Scheduler : ordonnancer un atelier pour livrer à l'heure

**Français** | [English](README.en.md) | [日本語](README.ja.md)

**Retard total réduit de 78 % face à « premier arrivé, premier servi »** sur l'instance classique
`la01` (10 commandes, 5 machines) : 1 149 → 252, optimum prouvé en quelques secondes,
et 3 commandes en retard au lieu de 6.

![Application](docs/capture.png)

## Le problème

Chaque commande suit sa gamme (une suite d'opérations sur des machines précises) et a une date de
livraison promise. Une machine ne traite qu'une opération à la fois. Dans quel ordre lancer les
opérations pour accumuler le moins de retard ?

Option : un **temps de changement de série** (nettoyage, réglage) quand deux familles de produits
se suivent sur une machine.

## Le modèle en 5 lignes

```
min  Σⱼ Tⱼ                                      retard total
s.c. Sⱼ,ₖ₊₁ ≥ Sⱼ,ₖ + pⱼ,ₖ                         gamme : opérations dans l'ordre
     NoOverlap({[Sⱼ,ₖ , Sⱼ,ₖ + pⱼ,ₖ] : machine m}) une opération à la fois par machine
     familles ≠ sur m ⇒ écart ≥ s                 changement de série
     Tⱼ = max(0, Cⱼ − dⱼ)                         retard de la commande j
```

Résolu avec OR-Tools CP-SAT (variables d'intervalle). Une seconde passe raccourcit le makespan
sans dégrader le retard.

## Résultats

Le gain est mesuré sur 50 ateliers (`la01` à `la05`, 10 jeux de dates de livraison chacun),
sans puis avec nettoyage. La seconde référence, « date de livraison la plus proche d'abord »,
est plus exigeante que « premier arrivé ».

| | Sans changement de série | Avec changement de série (20) |
|---|---|---|
| Retard moyen, premier arrivé | 1 510 | 2 355 |
| Retard moyen, date la plus proche | 736 | 1 493 |
| **Retard moyen, CP-SAT** | **367** | **794** |
| **Réduction médiane vs premier arrivé** | **77 %** (min 49, max 99) | **67 %** (min 42, max 81) |
| Réduction médiane vs date la plus proche | 51 % | 48 % |
| Optimum prouvé (limite 20 s + passe makespan) | 34 / 50 | 7 / 50 |
| Makespan moyen : premier arrivé → CP-SAT | 732 → 753 (+3 %) | 853 → 837 (−2 %) |

Quand l'optimum n'est pas prouvé dans la limite, la solution reste réalisable et vérifiée :
le gain affiché est un minimum.

**Contrôle du modèle :** en mode makespan, il retrouve la valeur optimale publiée pour `la01` (666),
et un vérificateur indépendant du solveur recontrôle chaque planning (gammes, chevauchements,
nettoyages).

## Lancer le projet

```bash
python -m venv .venv
.venv\Scripts\activate       # Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
pytest                       # tests, environ 1 min
python scripts/benchmark.py  # reproduit le tableau (30 à 40 min)
```

Notebook commenté : [notebooks/analyse.ipynb](notebooks/analyse.ipynb).

## Données

Instances de Lawrence `la01` à `la05` issues de
l'[OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/jobshopinfo.html) (J. E. Beasley).
Elles n'ont ni dates de livraison ni familles produit : les deux sont générées avec une graine
fixée (date = charge de la commande × coefficient tiré entre 1,3 et 2,2).

## Transposition industrielle

| Secteur | Même modèle pour |
|---|---|
| Agroalimentaire | planning de production avec nettoyage entre recettes |
| Ferroviaire | ordonnancement des lignes d'assemblage, créneaux de maintenance |
| Automobile | planning d'atelier multi-postes (le séquencement de ligne demande d'autres contraintes) |

## Limites

- Durées connues à l'avance, pas de panne ni d'aléa.
- Toutes les commandes sont disponibles au démarrage.
- Pas de contraintes de personnel ou d'outillage.
- Au-delà de quelques dizaines de commandes, il faudrait accepter des solutions non prouvées optimales.

## Structure

```
jobshop/     données, règles de priorité, modèle CP-SAT, vérification, Gantt
app.py       application Streamlit
scripts/     banc d'essai
notebooks/   analyse pas à pas
tests/       tests
data/        instances OR-Library
docs/        capture et résultats détaillés (CSV)
```
