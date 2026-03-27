# AI SQL Analyst

AI SQL Analyst is a Streamlit app that turns a small set of natural-language business questions into deterministic SQL, runs them in DuckDB, and returns SQL-powered answers with a table, chart, and explanation.

## What It Does

- Upload a CSV or use the bundled sample dataset
- Load the active dataset into a DuckDB table named `data`
- Show preview rows, row count, columns, and schema
- Route supported questions into deterministic intents
- Generate clear SQL templates instead of freeform SQL
- Return generated SQL, a result table, a chart, and a short explanation
- Gracefully fall back on unsupported questions

## Supported Example Questions

- Which region drives the most revenue?
- What is the monthly sales trend?
- Top 5 categories by sales
- Average order value by category
- Count customers by state

## Project Files

- `app.py`: Streamlit UI
- `db.py`: DuckDB connection and table helpers
- `nl_to_intent.py`: deterministic natural-language routing
- `sql_templates.py`: SQL templates and chart recommendations
- `executor.py`: safe query execution
- `visualizer.py`: simple chart rendering
- `sample_data/sales.csv`: bundled sample dataset

## Local Setup

1. Create and activate a virtual environment.
2. Install the dependencies:

```bash
pip install -r requirements.txt
```

3. Start the app locally:

```bash
streamlit run app.py
```

4. Open the local URL shown by Streamlit in your browser.

## Render Deployment

Deploy this as a simple Python Web Service on [Render](https://render.com/). No Docker or Java setup is required.

1. Push this project to a Git repository.
2. In Render, create a new `Web Service`.
3. Connect the repository.
4. Set the environment to `Python 3`.
5. Use this build command:

```bash
pip install -r requirements.txt
```

6. Use this start command:

```bash
streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
```

7. Deploy the service.

## Reliability Notes

- The app uses DuckDB only.
- The table name is always `data`.
- SQL is generated from deterministic templates only.
- Unsupported questions are handled safely instead of guessed.
