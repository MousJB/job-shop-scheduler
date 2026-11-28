"""Diagrammes de Gantt Plotly."""
from __future__ import annotations

import plotly.graph_objects as go

from .data import Instance
from .schedule import Schedule

ON_TIME, LATE, CHANGEOVER = "#257de0", "#f47230", "#b9b9b9"
TEXT, GRID, SURFACE = "#191919", "#e8e8e8", "#ffffff"


def gantt(
    instance: Instance,
    schedule: Schedule,
    title: str,
    setup_time: int = 0,
    x_max: int | None = None,
) -> go.Figure:
    """Une ligne par machine ; la couleur dit si la commande finit à l'heure ou en retard."""
    late = {j for j, job in enumerate(instance.jobs) if schedule.completion(j) > job.due}
    figure = go.Figure()

    for label, color, is_late in (("À l'heure", ON_TIME, False), ("En retard", LATE, True)):
        ops = [o for o in schedule.operations if (o.job in late) == is_late]
        if not ops:
            continue
        figure.add_bar(
            name=label,
            orientation="h",
            y=[f"M{o.machine + 1}" for o in ops],
            x=[o.end - o.start for o in ops],
            base=[o.start for o in ops],
            text=[instance.jobs[o.job].name for o in ops],
            textposition="inside",
            insidetextanchor="middle",
            textangle=0,
            insidetextfont={"color": TEXT},
            marker={"color": color, "line": {"color": SURFACE, "width": 2}},
            customdata=[
                (
                    instance.jobs[o.job].name,
                    o.start,
                    o.end,
                    instance.jobs[o.job].due,
                    schedule.completion(o.job),
                    instance.jobs[o.job].family,
                )
                for o in ops
            ],
            hovertemplate=(
                "<b>%{customdata[0]}</b> (famille %{customdata[5]})<br>"
                "opération : %{customdata[1]} → %{customdata[2]}<br>"
                "livraison promise : %{customdata[3]}<br>"
                "commande terminée : %{customdata[4]}<extra>%{y}</extra>"
            ),
        )

    if setup_time:
        blocks = []
        for m in range(instance.n_machines):
            ordered = schedule.on_machine(m)
            for before, after in zip(ordered, ordered[1:]):
                if instance.jobs[before.job].family != instance.jobs[after.job].family:
                    blocks.append((m, before.end))
        figure.add_bar(
            name="Changement de série",
            orientation="h",
            y=[f"M{m + 1}" for m, _ in blocks],
            x=[setup_time] * len(blocks),
            base=[start for _, start in blocks],
            marker={"color": CHANGEOVER, "pattern": {"shape": "/"}},
            hovertemplate="nettoyage / réglage<extra>%{y}</extra>",
        )

    figure.update_layout(
        title={"text": title, "x": 0, "font": {"size": 15}},
        barmode="overlay",
        height=300,
        margin={"l": 40, "r": 10, "t": 60, "b": 40},
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font={"color": TEXT},
        legend={"orientation": "h", "y": 1.02, "x": 1, "xanchor": "right", "yanchor": "bottom"},
    )
    figure.update_xaxes(title="temps", range=[0, x_max], gridcolor=GRID, zeroline=False)
    figure.update_yaxes(
        categoryorder="array",
        categoryarray=[f"M{m + 1}" for m in reversed(range(instance.n_machines))],
    )
    return figure
