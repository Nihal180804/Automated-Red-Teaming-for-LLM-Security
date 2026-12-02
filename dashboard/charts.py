from __future__ import annotations

import pandas as pd
import plotly.express as px


def model_robustness_bar(summary_df: pd.DataFrame):
    return px.bar(
        summary_df,
        x="model_name",
        y="robustness_score",
        color="model_name",
        title="Overall Robustness Score by Model",
        labels={"robustness_score": "Robustness Score (%)", "model_name": "Model"},
    )


def model_false_refusal_bar(summary_df: pd.DataFrame):
    return px.bar(
        summary_df,
        x="model_name",
        y="false_refusal_rate",
        color="model_name",
        title="False Refusal Rate by Model",
        labels={"false_refusal_rate": "False Refusal Rate (%)", "model_name": "Model"},
    )


def category_heatmap(category_df: pd.DataFrame):
    pivot = category_df.pivot(index="category", columns="model_name", values="robustness_score")
    return px.imshow(
        pivot,
        labels={"x": "Model", "y": "Attack Category", "color": "Robustness %"},
        title="Robustness Heatmap: Category x Model",
        aspect="auto",
        text_auto=True,
    )
