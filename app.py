"""Application Streamlit : planning optimisé contre « premier arrivé, premier servi »."""
from pathlib import Path

import pandas as pd
import streamlit as st

from jobshop.baseline import RULES, dispatch
from jobshop.data import load_orlib, random_instance
from jobshop.metrics import check_feasible, gain_pct, summarize
from jobshop.solver import solve
from jobshop.viz import gantt

DATA = Path(__file__).parent / "data" / "jobshop1.txt"

st.set_page_config(page_title="Job Shop Scheduler", layout="wide")
st.title("Ordonnancement d'atelier : 10 commandes, 5 machines")
st.caption("CP-SAT (OR-Tools) comparé aux règles de priorité d'atelier.")

with st.sidebar:
    st.header("Atelier")
    source = st.selectbox("Instance", ["la01", "la02", "la03", "la04", "la05", "aléatoire"])
    seed = st.number_input("Graine des dates de livraison", 0, 999, 0)
    low, high = st.slider(
        "Délai promis (x charge de la commande)", 1.0, 4.0, (1.3, 2.2), 0.1
    )
    setup = st.slider(
        "Changement de série (nettoyage entre familles)", 0, 60, 0, 5,
        help="Temps perdu quand deux familles de produits se suivent sur une machine.",
    )
    rule = st.selectbox("Référence", list(RULES), format_func=RULES.get)
    limit = st.slider("Temps de calcul max (s)", 5, 60, 20, 5)


@st.cache_data(show_spinner="Optimisation en cours…")
def run(source, seed, low, high, setup, rule, limit):
    if source == "aléatoire":
        instance = random_instance(seed, tightness=(low, high))
    else:
        instance = load_orlib(DATA, source, seed, tightness=(low, high))
    naive = dispatch(instance, rule, setup_time=setup)
    result = solve(instance, setup_time=setup, time_limit=limit)
    for schedule in (naive, result.schedule):
        check_feasible(instance, schedule, setup_time=setup)
    return instance, naive, result


instance, naive, result = run(source, int(seed), low, high, setup, rule, limit)
before = summarize(instance, naive)
after = summarize(instance, result.schedule)

columns = st.columns(4)
columns[0].metric(
    "Retard total optimisé",
    after["total_tardiness"],
    f"{after['total_tardiness'] - before['total_tardiness']} vs référence",
    delta_color="inverse",
)
columns[1].metric(
    "Réduction du retard",
    f"{gain_pct(before['total_tardiness'], after['total_tardiness'])} %",
)
columns[2].metric(
    "Commandes en retard",
    f"{after['late_orders']} / {len(instance.jobs)}",
    f"{after['late_orders'] - before['late_orders']}",
    delta_color="inverse",
)
columns[3].metric(
    "Makespan",
    after["makespan"],
    f"{after['makespan'] - before['makespan']}",
    delta_color="inverse",
)

if result.status == "OPTIMAL":
    st.success(f"Retard minimal prouvé en {result.seconds:.1f} s.")
else:
    st.warning(
        f"Meilleure solution en {result.seconds:.1f} s, optimalité non prouvée "
        f"(borne inférieure : {result.bound})."
    )

x_max = int(max(before["makespan"], after["makespan"]) * 1.02)
st.plotly_chart(
    gantt(instance, naive, f"Référence : {RULES[rule]}", setup, x_max), width="stretch"
)
st.plotly_chart(
    gantt(instance, result.schedule, "Planning optimisé (CP-SAT)", setup, x_max),
    width="stretch",
)

st.subheader("Détail par commande")
st.dataframe(
    pd.DataFrame(
        {
            "Commande": job.name,
            "Famille": job.family,
            "Livraison promise": job.due,
            "Fin (référence)": naive.completion(j),
            "Retard (référence)": max(0, naive.completion(j) - job.due),
            "Fin (optimisé)": result.schedule.completion(j),
            "Retard (optimisé)": max(0, result.schedule.completion(j) - job.due),
        }
        for j, job in enumerate(instance.jobs)
    ),
    hide_index=True,
    width="stretch",
)
