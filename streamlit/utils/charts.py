"""Plotly chart builders for SpendWise."""

import pandas as pd
import plotly.express as px

PALETTE = [
    "#1D8A68",
    "#123C32",
    "#75A68E",
    "#A7C6B4",
    "#4E806B",
    "#C7D9CE",
    "#2F6251",
    "#8FB29F",
    "#E6A23C",
    "#D95D5D",
]


def _polish(figure, height=360):
    figure.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=30, b=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#45524B"),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#E7EBE7",
            font=dict(family="Inter, sans-serif", color="#202923"),
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return figure


def category_pie(expenses):
    if expenses.empty:
        return None
    data = expenses.groupby("category", as_index=False)["amount"].sum()
    figure = px.pie(
        data,
        names="category",
        values="amount",
        hole=0.58,
        color_discrete_sequence=PALETTE,
        custom_data=["amount"],
    )
    figure.update_traces(
        textposition="inside",
        textinfo="label+percent",
        textfont=dict(family="Inter, sans-serif", size=12),
        hovertemplate="%{label}<br>₹%{customdata[0]:,.2f}<br>%{percent}<extra></extra>",
    )
    return _polish(figure)


def monthly_bar(expenses):
    if expenses.empty:
        return None
    data = expenses.copy()
    data["month"] = pd.to_datetime(data["date"]).dt.to_period("M").dt.to_timestamp()
    data = data.groupby("month", as_index=False)["amount"].sum()
    figure = px.bar(
        data,
        x="month",
        y="amount",
        color_discrete_sequence=[PALETTE[0]],
        labels={"month": "Month", "amount": "Spending (₹)"},
        hover_data={"amount": ":,.2f"},
    )
    figure.update_xaxes(dtick="M1", tickformat="%b %Y", showgrid=False)
    figure.update_yaxes(
        tickprefix="₹",
        tickformat=",.0f",
        gridcolor="#EEF1EE",
        zeroline=False,
    )
    return _polish(figure)


def daily_line(expenses):
    if expenses.empty:
        return None
    data = expenses.copy()
    data["date"] = pd.to_datetime(data["date"])
    data = data.groupby("date", as_index=False)["amount"].sum()
    figure = px.line(
        data,
        x="date",
        y="amount",
        markers=True,
        color_discrete_sequence=[PALETTE[1]],
        labels={"date": "Date", "amount": "Spending (₹)"},
        hover_data={"amount": ":,.2f"},
    )
    figure.update_xaxes(showgrid=False)
    figure.update_yaxes(
        tickprefix="₹",
        tickformat=",.0f",
        gridcolor="#EEF1EE",
        zeroline=False,
    )
    return _polish(figure)


def payment_donut(expenses):
    if expenses.empty:
        return None
    data = expenses.groupby("payment_method", as_index=False)["amount"].sum()
    figure = px.pie(
        data,
        names="payment_method",
        values="amount",
        hole=0.58,
        color_discrete_sequence=PALETTE,
        custom_data=["amount"],
    )
    figure.update_traces(
        textinfo="label+percent",
        textfont=dict(family="Inter, sans-serif", size=12),
        hovertemplate="%{label}<br>₹%{customdata[0]:,.2f}<br>%{percent}<extra></extra>",
    )
    return _polish(figure)
