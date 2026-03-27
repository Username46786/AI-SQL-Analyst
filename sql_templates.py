from dataclasses import dataclass


@dataclass
class SQLTemplateResult:
    sql: str
    chart_type: str


def quote_identifier(identifier: str) -> str:
    return f'"{identifier}"'


def _format_select_list(columns: list[str]) -> str:
    return ", ".join(quote_identifier(column) for column in columns)


def build_sql_template(intent: str, params: dict) -> SQLTemplateResult:
    if intent == "top_n_by_metric":
        sql = f"""
SELECT
    {quote_identifier(params["dimension"])} AS dimension,
    {params["aggregation"]}({quote_identifier(params["metric_column"])}) AS {params["metric_label"]}
FROM data
GROUP BY 1
ORDER BY 2 DESC
LIMIT {int(params["limit"])}
""".strip()
        return SQLTemplateResult(sql=sql, chart_type="bar")

    if intent == "group_aggregate":
        sql = f"""
SELECT
    {quote_identifier(params["dimension"])} AS dimension,
    {params["aggregation"]}({quote_identifier(params["metric_column"])}) AS {params["metric_label"]}
FROM data
GROUP BY 1
ORDER BY 2 DESC
""".strip()
        return SQLTemplateResult(sql=sql, chart_type="bar")

    if intent == "time_trend":
        sql = f"""
SELECT
    DATE_TRUNC('month', {quote_identifier(params["date_column"])}) AS period,
    {params["aggregation"]}({quote_identifier(params["metric_column"])}) AS {params["metric_label"]}
FROM data
GROUP BY 1
ORDER BY 1
""".strip()
        return SQLTemplateResult(sql=sql, chart_type="line")

    if intent == "simple_filter":
        sql = f"""
SELECT
    {_format_select_list(params["select_columns"])}
FROM data
WHERE {quote_identifier(params["filter_column"])} = '{params["filter_value"]}'
LIMIT {int(params["limit"])}
""".strip()
        return SQLTemplateResult(sql=sql, chart_type="table")

    if intent == "count_by_dimension":
        metric_expr = (
            f"COUNT(DISTINCT {quote_identifier(params['metric_column'])})"
            if params.get("distinct")
            else "COUNT(*)"
        )
        sql = f"""
SELECT
    {quote_identifier(params["dimension"])} AS dimension,
    {metric_expr} AS {params["metric_label"]}
FROM data
GROUP BY 1
ORDER BY 2 DESC, 1 ASC
""".strip()
        return SQLTemplateResult(sql=sql, chart_type="bar")

    raise ValueError(f"Unsupported intent: {intent}")
