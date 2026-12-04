import streamlit as st

from pipeline.dashboard.navigate import center_nav as cn

st.markdown("<h1 style='text-align: center;'>Air Quality Dashboard</h1>", unsafe_allow_html=True)
cn()
