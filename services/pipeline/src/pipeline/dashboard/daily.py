import streamlit as st
from lucide import lucide_icon

from pipeline.dashboard.load_insight_dashboard import insight_to_dashboard as insight

daily_df, city, date_df, category, days, insight_text = insight()

aqi_icons = {
    "Good": lucide_icon("leaf", stroke="#22c55e"),  # Green
    "Fair": lucide_icon("wind", stroke="#eab308"),  # Yellow
    "Moderate": lucide_icon("circle-alert", stroke="#f97316"),  # Orange
    "Poor": lucide_icon("triangle-alert", stroke="#ef4444"),  # Red
    "Very Poor": lucide_icon("shield-alert", stroke="#a855f7"),  # Purple
}


def align_content(day, date, aqi, category):
    day_col, date_col, aqi_col, cat_col = st.columns([1, 2, 0.5, 2])

    with day_col:
        st.markdown(str(day))

    with date_col:
        st.markdown(str(date))

    with aqi_col:
        st.markdown(str(aqi))

    with cat_col:
        icons = aqi_icons.get(category)

        with st.container(horizontal=True):
            if icons is not None:
                st.image(icons, width=16)
            st.markdown(str(category))


def daily_summary():
    chosen_city = st.selectbox(
        "City", sorted(city.unique()), index=None, placeholder="Choose a city:", label_visibility="collapsed"
    )

    with st.container(border=True):
        align_content("Daily", "Date", "AQI", "Category")

    if chosen_city:
        selected_city = city == chosen_city

        new_daily = daily_df[selected_city]
        new_date = date_df[selected_city]
        new_cat = category[selected_city]
        new_days = days[selected_city]
        new_insight = insight_text[selected_city]

        # Pagination - 10 records per page
        records_per_page = 10
        total_pages = (len(new_daily) + records_per_page - 1) // records_per_page

        # Reserve the display area above the pagination
        records_container = st.container()

        # Pagination stays at the bottom
        pages = st.pagination(num_pages=total_pages, max_visible_pages=10, bind="query-params", key="selected_page")

        start_idx = (pages - 1) * records_per_page
        end_idx = start_idx + records_per_page

        # Display only the records for the selected page
        with records_container:
            for day, date, daily, cat, insight in zip(
                new_days.iloc[start_idx:end_idx],
                new_date.iloc[start_idx:end_idx],
                new_daily.iloc[start_idx:end_idx],
                new_cat.iloc[start_idx:end_idx],
                new_insight.iloc[start_idx:end_idx],
            ):
                with st.container(border=True):
                    align_content(day, date, daily, cat)
                    with st.expander("Show daily insight"):
                        st.write(insight)
