"""
dashboard/pages/p11_assistant.py  —  Bonus 5: Ask-the-Data Assistant
Thin wrapper that delegates to dashboard/genai_assistant.py.
"""
import streamlit as st
from dashboard.genai_assistant import render as _render_assistant


def render(data: dict, filters: dict):
    _render_assistant(data)
