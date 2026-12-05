"""Plotly 차트."""
from __future__ import annotations

import plotly.graph_objects as go

from utils.scoring import SCORE_LABELS, WEIGHTS
from utils.ui import FONT_FAMILY, SCORE_COLORS

_LAYOUT = dict(
    font=dict(family=FONT_FAMILY.replace("'", ""), color="#4A4A4A"),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=40, b=10),
)


def stacked_contribution(results: list[dict]) -> go.Figure:
    """배우별 최종 점수를 항목별 기여도(점수×가중치)로 쌓아 보여준다."""
    names = [f"{r['rank']}위 {r['actor']['name']}" for r in results][::-1]
    fig = go.Figure()
    for key, label in SCORE_LABELS.items():
        values = [round(r["scores"][key] * WEIGHTS[key], 1) for r in results][::-1]
        fig.add_bar(y=names, x=values, name=f"{label} ({WEIGHTS[key] * 100:.0f}%)", orientation="h",
                    marker=dict(color=SCORE_COLORS[key], line=dict(color="#FFFFFF", width=1.5)),
                    hovertemplate=f"{label}: %{{x}}점<extra></extra>")
    for r in results:
        fig.add_annotation(x=r["total"] + 1.5, y=f"{r['rank']}위 {r['actor']['name']}",
                           text=f"<b>{r['total']:.1f}</b>", showarrow=False, xanchor="left")
    fig.update_layout(barmode="stack", height=90 + 56 * len(results), title="최종 적합도 (항목별 기여도)",
                      xaxis=dict(range=[0, 110], gridcolor="#ECECEC", title=None),
                      legend=dict(orientation="h", y=-0.15), **_LAYOUT)
    return fig


def radar(results: list[dict]) -> go.Figure:
    labels = list(SCORE_LABELS.values())
    fig = go.Figure()
    palette = ["#111111", "#C94C4C", "#6B6B6B", "#9C9C9C", "#C9C9C9"]
    dashes = ["solid", "dash", "dot", "dashdot", "longdash"]
    for i, r in enumerate(results):
        values = [r["scores"][k] for k in SCORE_LABELS]
        fig.add_trace(go.Scatterpolar(r=values + values[:1], theta=labels + labels[:1],
                                      name=f"{r['rank']}위 {r['actor']['name']}", fill="toself",
                                      opacity=0.28 if i else 0.55, line=dict(color=palette[i % len(palette)],
                                                                           dash=dashes[i % len(dashes)], width=2.5),
                                      fillcolor=palette[i % len(palette)]))
    fig.update_layout(title="항목별 적합도 비교", height=420,
                      polar=dict(radialaxis=dict(range=[0, 100], gridcolor="#E2E2E2"),
                                 angularaxis=dict(gridcolor="#E2E2E2")),
                      legend=dict(orientation="h", y=-0.1), **_LAYOUT)
    return fig


def genre_bar(distribution: dict[str, int]) -> go.Figure:
    fig = go.Figure(go.Bar(x=list(distribution.keys()), y=list(distribution.values()),
                           marker=dict(color=list(distribution.values()), colorscale=[[0, "#D0D0D0"], [1, "#111111"]],
                                       line=dict(color="#FFFFFF", width=1)),
                           hovertemplate="%{x}: %{y}명<extra></extra>"))
    fig.update_layout(title="전문 장르별 배우 분포", height=320,
                      xaxis=dict(tickangle=-45), yaxis=dict(gridcolor="#ECECEC"), **_LAYOUT)
    return fig


def history_line(rows: list[dict]) -> go.Figure:
    """배우별 매칭 이력 점수 추이 (매칭 순서대로, x축은 '작품명 + 일시' 라벨)."""
    rows = list(reversed(rows))
    labels = [f"{i}. {r['project_title']}<br>{str(r['matched_at'])[5:16]}" for i, r in enumerate(rows, start=1)]
    fig = go.Figure(go.Scatter(
        x=labels, y=[r["total_score"] for r in rows], mode="lines+markers+text",
        text=[f"{r['total_score']:.1f}" for r in rows], textposition="top center",
        customdata=[f"{r['project_title']} · {r['role_name']} ({r['rank']}위)" for r in rows],
        hovertemplate="%{customdata}<br>%{y:.1f}점<extra></extra>",
        line=dict(color="#C94C4C", width=2.5), marker=dict(size=9, color="#111111")))
    fig.update_layout(title="매칭 점수 추이", height=300,
                      xaxis=dict(type="category", tickfont=dict(size=11)),
                      yaxis=dict(range=[0, 110], gridcolor="#ECECEC"), **_LAYOUT)
    return fig
