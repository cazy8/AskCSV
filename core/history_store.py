import streamlit as st
from time import monotonic


REQUEST_WINDOW_SECONDS = 60
MAX_REQUESTS_PER_WINDOW = 10


def init_session_state():
    if "dataframes" not in st.session_state:
        st.session_state.dataframes = {}
    if "history" not in st.session_state:
        st.session_state.history = []
    if "feedback" not in st.session_state:
        st.session_state.feedback = {}
    if "selected_sheet" not in st.session_state:
        st.session_state.selected_sheet = None
    if "question_text" not in st.session_state:
        st.session_state.question_text = ""
    if "request_timestamps" not in st.session_state:
        st.session_state.request_timestamps = []


def add_history_item(sheet, question, answer, answer_type):
    item = {
        "id": len(st.session_state.history),
        "sheet": sheet,
        "question": question,
        "answer": answer,
        "answer_type": answer_type,
    }
    st.session_state.history.append(item)
    return item


def get_history():
    return st.session_state.history


def set_feedback(history_index, value):
    st.session_state.feedback[history_index] = value


def allow_question_request() -> bool:
    now = monotonic()
    timestamps = [
        timestamp
        for timestamp in st.session_state.request_timestamps
        if now - timestamp < REQUEST_WINDOW_SECONDS
    ]
    if len(timestamps) >= MAX_REQUESTS_PER_WINDOW:
        st.session_state.request_timestamps = timestamps
        return False

    timestamps.append(now)
    st.session_state.request_timestamps = timestamps
    return True
