from pathlib import Path

import duckdb
import pandas as pd


def create_connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(database=":memory:")


def load_sample_dataframe(sample_path: str | Path) -> pd.DataFrame:
    return pd.read_csv(sample_path)


def load_csv_as_table(
    conn: duckdb.DuckDBPyConnection, csv_path: str, table_name: str = "data"
) -> None:
    conn.execute(
        f"""
        CREATE OR REPLACE TABLE {table_name} AS
        SELECT *
        FROM read_csv_auto(?, HEADER=TRUE)
        """,
        [csv_path],
    )


def load_dataframe_as_table(
    conn: duckdb.DuckDBPyConnection, dataframe: pd.DataFrame, table_name: str = "data"
) -> None:
    conn.register("incoming_df", dataframe)
    conn.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM incoming_df")


def get_preview_rows(
    conn: duckdb.DuckDBPyConnection, table_name: str = "data", limit: int = 8
) -> pd.DataFrame:
    return conn.execute(f"SELECT * FROM {table_name} LIMIT {int(limit)}").df()


def get_row_count(conn: duckdb.DuckDBPyConnection, table_name: str = "data") -> int:
    return conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]


def get_columns(conn: duckdb.DuckDBPyConnection, table_name: str = "data") -> list[str]:
    schema_df = conn.execute(f"DESCRIBE {table_name}").df()
    return schema_df["column_name"].tolist()


def get_schema(conn: duckdb.DuckDBPyConnection, table_name: str = "data") -> pd.DataFrame:
    schema_df = conn.execute(f"DESCRIBE {table_name}").df()
    return schema_df[["column_name", "column_type"]].rename(
        columns={"column_name": "column", "column_type": "type"}
    )


def get_dataset_summary(conn: duckdb.DuckDBPyConnection, table_name: str = "data") -> dict:
    return {
        "preview": get_preview_rows(conn, table_name=table_name),
        "row_count": get_row_count(conn, table_name=table_name),
        "columns": get_columns(conn, table_name=table_name),
        "schema": get_schema(conn, table_name=table_name),
    }
