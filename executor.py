from dataclasses import dataclass

import duckdb
import pandas as pd


@dataclass
class QueryExecutionResult:
    dataframe: pd.DataFrame
    error: str = ""

    @property
    def success(self) -> bool:
        return self.error == ""


def run_query(conn: duckdb.DuckDBPyConnection, sql: str) -> QueryExecutionResult:
    try:
        dataframe = conn.execute(sql).df()
        return QueryExecutionResult(dataframe=dataframe)
    except duckdb.Error as exc:
        return QueryExecutionResult(
            dataframe=pd.DataFrame(),
            error=f"SQL execution failed: {exc}",
        )
