import streamlit as st

from pipeline.dashboard.air_quality import air_quality_tab as air
from pipeline.dashboard.charts import gold_insight_comparison as gc
from pipeline.dashboard.charts import raw_gold_comparison as comp
from pipeline.dashboard.charts import show_aqi as aqi
from pipeline.dashboard.daily import daily_summary as daily


def show_daily():
    daily()


def show_air_quality():
    air()


def show_chart():
    aqi()
    comp()
    gc()


def center_nav():
    container = st.container(border=True)

    with container:
        _, center, _ = st.columns([1, 2, 1])

        # options menu
        with center:
            options = ["Daily", "Air Quality", "Charts"]
            selection = st.segmented_control("Weather", options, label_visibility="collapsed")
            if not selection:
                st.markdown("<h5 style='text-align: left;'>Please select an option.</h5>", unsafe_allow_html=True)

    # Dictionary
    air_nav = {"Daily": show_daily, "Air Quality": show_air_quality, "Charts": show_chart}

    if selection:
        air_nav[selection]()
