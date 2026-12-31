"""One function per chart. Each returns a Matplotlib figure."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

PALETTE = ["#1F5F8B", "#E08A1E", "#3A8F6B", "#B8456B", "#6B5B95", "#8C8C8C", "#C9B037"]
sns.set_theme(style="whitegrid", palette=PALETTE)


def _fig(title, xlabel="", ylabel=""):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    return fig, ax


def _top(df, col, n=6):
    """Keep the n biggest categories and group the rest as Other."""
    s = df[col].astype(str)
    return s.where(s.isin(s.value_counts().index[:n]), "Other")


def pie(df, cat):
    counts = _top(df, cat, 5).value_counts()
    fig, ax = _fig(f"Share of records by {cat}")
    ax.pie(counts, autopct="%1.1f%%", colors=PALETTE, startangle=90)
    ax.legend(counts.index, title=cat, loc="center left", bbox_to_anchor=(1, 0.5))
    return fig


def histogram(df, num):
    fig, ax = _fig(f"Distribution of {num}", num, "Records")
    sns.histplot(df[num], bins=30, ax=ax)
    return fig


def line(df, date, num):
    s = df.set_index(date)[num].resample("MS").mean()
    fig, ax = _fig(f"Monthly average {num}", "Month", f"Average {num}")
    ax.plot(s.index, s.values, marker="o")
    fig.autofmt_xdate()
    return fig


def bar(df, cat, num):
    s = df.groupby(_top(df, cat, 10))[num].mean().sort_values(ascending=False)
    fig, ax = _fig(f"Average {num} by {cat}", f"Average {num}", cat)
    sns.barplot(x=s.values, y=s.index, ax=ax, color=PALETTE[0])
    return fig


def scatter(df, x, y, cat):
    d = df.sample(min(len(df), 3000), random_state=1)
    fig, ax = _fig(f"{y} against {x} (up to 3,000 rows)", x, y)
    sns.scatterplot(data=d, x=x, y=y, hue=_top(d, cat, 5), alpha=0.5, ax=ax)
    ax.legend(title=cat)
    return fig


def box(df, cat, num):
    fig, ax = _fig(f"Spread of {num} by {cat}", cat, num)
    sns.boxplot(x=_top(df, cat), y=df[num], ax=ax)
    ax.tick_params(axis="x", rotation=30)
    return fig


def heatmap(df, nums):
    fig, ax = plt.subplots(figsize=(12, 8))
    sns.heatmap(df[nums].corr(), cmap="RdBu_r", center=0, annot=len(nums) <= 20,
                fmt=".1f", ax=ax)
    ax.set(title="Correlation between numeric columns", xlabel="Column", ylabel="Column")
    return fig


def area(df, date, cat):
    t = pd.crosstab(df[date].dt.to_period("M"), _top(df, cat, 5)).cumsum()
    fig, ax = _fig(f"Cumulative records over time by {cat}", "Month", "Records so far")
    ax.stackplot(t.index.to_timestamp(), t.T.values, labels=t.columns, colors=PALETTE)
    ax.legend(title=cat, loc="upper left")
    fig.autofmt_xdate()
    return fig


def count(df, cat):
    s = _top(df, cat, 10)
    fig, ax = _fig(f"Number of records per {cat}", "Records", cat)
    sns.countplot(y=s, order=s.value_counts().index, ax=ax, color=PALETTE[2])
    return fig


def violin(df, cat, num):
    fig, ax = _fig(f"Density of {num} by {cat}", cat, num)
    sns.violinplot(x=_top(df, cat, 5), y=df[num], cut=0, ax=ax)
    ax.tick_params(axis="x", rotation=30)
    return fig
