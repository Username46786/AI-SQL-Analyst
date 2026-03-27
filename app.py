from pathlib import Path

import pandas as pd
import streamlit as st

from db import create_connection, get_dataset_summary, load_dataframe_as_table, load_sample_dataframe
from executor import run_query
from nl_to_intent import classify_question, suggest_supported_questions
from sql_templates import build_sql_template
from visualizer import create_chart


st.set_page_config(
    page_title="AI SQL Analyst",
    page_icon=":bar_chart:",
    layout="wide",
)


SAMPLE_PATH = Path("sample_data") / "sales.csv"
EXAMPLE_QUESTIONS = [
    "Which region is generating the most revenue?",
    "How is monthly sales trending over time?",
    "Which 5 categories contribute the most total sales?",
    "What is the average order value by category?",
    "How many customers do we have in each state?",
    "Which segment performs best?",
]


def initialize_session() -> None:
    if "question" not in st.session_state:
        st.session_state.question = EXAMPLE_QUESTIONS[0]


def inject_styles() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background: linear-gradient(180deg, #f4f7fb 0%, #ffffff 35%);
            }
            .hero-card {
                background: rgba(255, 255, 255, 0.88);
                border: 1px solid rgba(15, 118, 110, 0.14);
                border-radius: 18px;
                padding: 1.2rem 1.25rem;
                box-shadow: 0 14px 30px rgba(15, 23, 42, 0.06);
                margin-bottom: 1rem;
            }
            .hero-kicker {
                color: #0f766e;
                font-size: 0.8rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
            }
            .hero-title {
                color: #0f172a;
                font-size: 2rem;
                font-weight: 700;
                margin: 0.15rem 0 0.35rem 0;
            }
            .hero-copy {
                color: #334155;
                margin: 0;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def load_active_dataframe(uploaded_file) -> tuple[pd.DataFrame, str]:
    if uploaded_file is not None:
        dataframe = pd.read_csv(uploaded_file)
        return dataframe, f"Uploaded file: {uploaded_file.name}"

    dataframe = load_sample_dataframe(SAMPLE_PATH)
    return dataframe, "Using bundled sample dataset"


def render_dataset_overview(summary: dict) -> None:
    st.subheader("Dataset Overview")

    metric_cols = st.columns(3)
    metric_cols[0].metric("Rows", f"{summary['row_count']:,}")
    metric_cols[1].metric("Columns", len(summary["columns"]))
    metric_cols[2].metric("Table", "data")

    preview_col, schema_col = st.columns([1.5, 1])
    with preview_col:
        st.markdown("**Preview**")
        st.dataframe(summary["preview"], use_container_width=True, hide_index=True)

    with schema_col:
        st.markdown("**Columns**")
        st.write(", ".join(summary["columns"]) if summary["columns"] else "No columns found.")
        st.markdown("**Schema**")
        st.dataframe(summary["schema"], use_container_width=True, hide_index=True)


def build_what_this_shows(intent: str, result_df: pd.DataFrame) -> str:
    if result_df.empty:
        return "The query completed successfully, but there were no matching rows in the dataset for this question."

    first_row = result_df.iloc[0]

    if intent == "top_n_by_metric":
        return f"The leading result is {first_row.iloc[0]} with {first_row.iloc[1]:,.2f} in the selected metric."

    if intent == "group_aggregate":
        return f"The highest grouped value appears in {first_row.iloc[0]}, averaging {first_row.iloc[1]:,.2f}."

    if intent == "time_trend":
        peak_row = result_df.sort_values(result_df.columns[1], ascending=False).iloc[0]
        peak_month = pd.to_datetime(peak_row.iloc[0]).strftime("%B %Y")
        return f"The trend summarizes monthly performance, with the strongest month in {peak_month} totaling {peak_row.iloc[1]:,.2f}."

    if intent == "count_by_dimension":
        return f"{first_row.iloc[0]} has the largest count at {int(first_row.iloc[1]):,}."

    if intent == "simple_filter":
        return f"The filtered view returns {len(result_df):,} matching rows for quick inspection."

    return "The analysis completed successfully."


def build_how_sql_answered(intent: str, sql: str, result_df: pd.DataFrame) -> str:
    if intent == "top_n_by_metric":
        return "The SQL grouped rows by the requested dimension, summed the metric, sorted the results from highest to lowest, and applied a limit to return the top performers."

    if intent == "group_aggregate":
        return "The SQL grouped the dataset by the requested business dimension and used an aggregate calculation to compare average performance across groups."

    if intent == "time_trend":
        return "The SQL truncated the date column to month level, aggregated sales within each month, and ordered the results chronologically to create a trend series."

    if intent == "count_by_dimension":
        return "The SQL grouped the dataset by the requested dimension and counted records for each group so the largest concentration appears first."

    if intent == "simple_filter":
        return "The SQL filtered the `data` table to matching rows only and returned a compact result set for quick review."

    return f"The SQL used a deterministic template against the `data` table and returned {len(result_df):,} rows."


def render_supported_questions(summary: dict) -> None:
    st.subheader("Supported Questions")
    st.caption("These are deterministic question patterns the app can answer reliably.")
    filtered_prompts = suggest_supported_questions(summary["columns"])

    support_cols = st.columns(2)
    for index, prompt in enumerate(filtered_prompts):
        with support_cols[index % 2]:
            st.markdown(f"- {prompt}")


def render_fallback(intent_result) -> None:
    st.warning(intent_result.message)
    if intent_result.suggestions:
        st.markdown("**Try one of these supported questions instead:**")
        suggestion_cols = st.columns(2)
        for index, prompt in enumerate(intent_result.suggestions[:6]):
            with suggestion_cols[index % 2]:
                if st.button(prompt, key=f"suggestion_{index}", use_container_width=True):
                    st.session_state.question = prompt
                    st.rerun()


def main() -> None:
    initialize_session()
    inject_styles()

    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-kicker">Natural Language To SQL</div>
            <div class="hero-title">AI SQL Analyst</div>
            <p class="hero-copy">
                Upload a CSV, ask a business question in plain English, and get SQL-powered answers
                from a DuckDB query engine with a clean result table, chart, and explanation.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("Data Source")
        uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
        st.caption("DuckDB query engine with deterministic SQL templates")
        st.markdown("**Example prompts**")
        for example in EXAMPLE_QUESTIONS:
            if st.button(example, use_container_width=True):
                st.session_state.question = example

        st.info(
            "This app returns SQL-powered answers by mapping supported questions to fixed intents and generated SQL templates."
        )

    dataframe, source_label = load_active_dataframe(uploaded_file)
    conn = create_connection()
    load_dataframe_as_table(conn, dataframe, table_name="data")
    summary = get_dataset_summary(conn, "data")

    source_col, question_col = st.columns([1, 2])
    with source_col:
        st.success(source_label)
    with question_col:
        st.caption("Ask about revenue, sales, customers, categories, states, or monthly trends using natural language.")

    render_dataset_overview(summary)
    render_supported_questions(summary)

    st.subheader("Ask In Natural Language")
    question = st.text_input(
        "Business question",
        key="question",
        placeholder="Example: Which region is generating the most revenue?",
    )

    intent_result = classify_question(question, summary["columns"])

    if intent_result.intent == "unsupported":
        render_fallback(intent_result)
        return

    template = build_sql_template(intent_result.intent, intent_result.params)
    query_result = run_query(conn, template.sql)

    st.subheader("Analysis Output")
    output_cols = st.columns([1, 1])
    with output_cols[0]:
        st.markdown("**Detected intent**")
        st.code(intent_result.intent, language="text")
    with output_cols[1]:
        st.markdown("**Generated SQL**")
        st.code(template.sql, language="sql")

    if not query_result.success:
        st.error(query_result.error)
        return

    figure = create_chart(template.chart_type, query_result.dataframe, question)
    what_this_shows = build_what_this_shows(intent_result.intent, query_result.dataframe)
    how_sql_answered = build_how_sql_answered(
        intent_result.intent, template.sql, query_result.dataframe
    )

    st.markdown("**Result table**")
    st.dataframe(query_result.dataframe, use_container_width=True, hide_index=True)

    st.markdown("**Chart**")
    if figure is not None:
        st.pyplot(figure, clear_figure=True, use_container_width=True)
    else:
        st.info("No chart available for this result.")

    explanation_cols = st.columns(2)
    with explanation_cols[0]:
        st.markdown("**What this shows**")
        st.write(what_this_shows)
    with explanation_cols[1]:
        st.markdown("**How the SQL answered it**")
        st.write(how_sql_answered)


if __name__ == "__main__":
    main()
