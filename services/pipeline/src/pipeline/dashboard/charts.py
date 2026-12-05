import pandas as pd
import plotly.express as px
import streamlit as st

from pipeline.dashboard.load_insight_dashboard import insight_to_dashboard as insight
from pipeline.dashboard.raw_n_gold import raw_gold as comparison

daily_df, city, date_df, insight_cat, category, _ = insight()
comp, gold_category = comparison()


def show_aqi():
    chosen_city = st.selectbox(
        "City", sorted(city.unique()), index=None, placeholder="Choose a city:", label_visibility="collapsed"
    )
    if chosen_city:
        selected_city = city == chosen_city

        chart_df = pd.DataFrame(
            {
                "Date": pd.to_datetime(date_df[selected_city], format="%B %d, %Y"),
                "24-hour average AQI": daily_df[selected_city],
            }
        ).sort_values("Date")

        fig = px.line(chart_df, x="Date", y="24-hour average AQI", title=f"{chosen_city} AQI over time")
        st.plotly_chart(fig)


def raw_gold_comparison():
    st.subheader("Raw vs Gold")
    st.markdown("Average pollutant levels by source")
    bar_chart_raw = px.bar(comp, x="Pollutants", y=["Raw", "Gold"], barmode="group")
    st.plotly_chart(bar_chart_raw)


def gold_insight_comparison():
    st.subheader("Gold and Insight: Combined Categories")

    categories = pd.concat([gold_category, insight_cat], ignore_index=True)

    counts = categories.value_counts().reset_index()
    counts.columns = ["Category", "Count"]

    fig = px.pie(counts, names="Category", values="Count")
    st.plotly_chart(fig)
