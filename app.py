import pandas as pd
import streamlit as st
from core.data_loader import load_uploaded_files
from core.agent import answer_question
from core.history_store import allow_question_request, init_session_state, add_history_item, get_history, set_feedback

st.set_page_config(page_title="AI CSV/Excel Explorer", page_icon="📊", layout="wide")

init_session_state()

st.title("AI-powered CSV / Excel Explorer")

st.markdown(
    "Upload one or more CSV/Excel files, inspect sheets, and ask natural-language questions."
)

with st.expander("How this app meets the challenge and stays secure", expanded=True):
    st.markdown(
        "- Uploads multiple CSV/Excel files and previews top-N rows from any sheet or file.\n"
        "- Supports natural-language questions with prompt history and feedback capture.\n"
        "- Can generate charts for simple analysis requests.\n"
        "- The core risk is LLM-generated code execution, so the app validates code with AST rules, uses a restricted execution namespace, and avoids exposing the full Python builtins.\n"
        "- File uploads are validated by size and shape before parsing, and the app keeps data in-session rather than persisting raw files.\n"
        "- Question length is capped and empty submissions are rejected to reduce abuse and wasted tokens.\n"
        "- The OpenAI key is expected to live in Streamlit secrets or environment variables only, never in source control."
    )

with st.sidebar:
    st.header("Files")
    uploaded_files = st.file_uploader(
        "Upload CSV or Excel files",
        type=["csv", "xlsx", "xls"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        try:
            dataframes = load_uploaded_files(uploaded_files)
            st.session_state.dataframes = dataframes
            st.success(f"Loaded {len(dataframes)} sheets from {len(uploaded_files)} file(s).")
        except Exception as e:
            st.error(f"Could not load files: {e}")
    elif st.session_state.get("dataframes"):
        st.session_state.dataframes = {}
        st.session_state.selected_sheet = None

    if st.session_state.get("dataframes"):
        sheet_names = list(st.session_state.dataframes.keys())
        selected_sheet = st.selectbox("Active sheet", sheet_names)
        st.session_state.selected_sheet = selected_sheet

    st.header("Prompt history")
    history = get_history()
    if history:
        for item in history:
            if st.button(item["question"], key=f"hist_{item['id']}"):
                st.session_state.question_text = item["question"]
                st.session_state.selected_sheet = item["sheet"]
                st.rerun()
    else:
        st.caption("No prompts yet.")

main_tab, ask_tab = st.tabs(["Data Explorer", "Ask a Question"])

with main_tab:
    if st.session_state.get("dataframes"):
        selected_sheet = st.session_state.get("selected_sheet") or next(iter(st.session_state.dataframes))
        df = st.session_state.dataframes[selected_sheet]
        st.subheader(f"Sheet: {selected_sheet}")
        n_rows = st.number_input("Number of rows to preview", min_value=1, max_value=1000, value=10, step=1)
        st.dataframe(df.head(n_rows), use_container_width=True)
    else:
        st.info("Upload files to start exploring.")

with ask_tab:
    if not st.session_state.get("dataframes"):
        st.info("Upload files to ask questions.")
    else:
        with st.form("question_form", clear_on_submit=True):
            question = st.text_area(
                "Ask a question about the selected sheet",
                value=st.session_state.get("question_text", ""),
                height=120,
            )
            submitted = st.form_submit_button("Ask")

        if submitted:
            if not question.strip():
                st.warning("Please enter a question before submitting.")
            elif len(question.strip()) > 1000:
                st.warning("Please keep the question shorter than 1000 characters.")
            elif not allow_question_request():
                st.warning("Too many requests. Please wait a minute before asking another question.")
            else:
                selected_sheet = st.session_state.get("selected_sheet") or next(iter(st.session_state.dataframes))
                df = st.session_state.dataframes[selected_sheet]
                with st.spinner("Generating answer..."):
                    result = answer_question(df, selected_sheet, question)
                st.session_state.question_text = ""
                add_history_item(selected_sheet, question, result["answer"], result["answer_type"])
                st.write(result["answer"])
                if result.get("table") is not None:
                    st.dataframe(result["table"], use_container_width=True)
                if result.get("chart") is not None:
                    st.pyplot(result["chart"])

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("👍 Useful"):
                        set_feedback(len(get_history()) - 1, "up")
                        st.success("Feedback recorded")
                with col2:
                    if st.button("👎 Not useful"):
                        set_feedback(len(get_history()) - 1, "down")
                        st.success("Feedback recorded")

st.markdown("---")
st.caption("Security note: LLM-generated code is sandboxed and only allowed to operate on the loaded dataframe.")
