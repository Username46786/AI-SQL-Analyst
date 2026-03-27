from dataclasses import dataclass, field
import re


@dataclass
class IntentResult:
    intent: str
    params: dict = field(default_factory=dict)
    message: str = ""


def _normalize_columns(columns: list[str]) -> set[str]:
    return {column.lower() for column in columns}


def _has_columns(known_columns: set[str], required: list[str]) -> bool:
    return all(column in known_columns for column in required)


def _extract_top_n(text: str, default: int = 5) -> int:
    match = re.search(r"top\s+(\d+)", text)
    return int(match.group(1)) if match else default


def _contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def classify_question(question: str, columns: list[str]) -> IntentResult:
    text = (question or "").strip().lower()
    if not text:
        return IntentResult(
            intent="unsupported",
            message="Enter a business question to analyze the dataset.",
        )

    known_columns = _normalize_columns(columns)

    if (
        _contains_any(text, ["monthly", "by month", "month over month"])
        and _contains_any(text, ["sales", "revenue", "trend"])
        and _has_columns(known_columns, ["order_date", "sales"])
    ):
        return IntentResult(
            intent="time_trend",
            params={
                "date_column": "order_date",
                "metric_column": "sales",
                "aggregation": "SUM",
                "metric_label": "total_sales",
                "grain": "month",
            },
        )

    if (
        _contains_any(text, ["count", "how many", "number of"])
        and "state" in text
        and _has_columns(known_columns, ["state", "customer_id"])
    ):
        return IntentResult(
            intent="count_by_dimension",
            params={
                "dimension": "state",
                "metric_column": "customer_id",
                "metric_label": "customer_count",
                "distinct": True,
            },
        )

    if (
        _contains_any(text, ["average order value", "avg order value", "average sales"])
        and "category" in text
        and _has_columns(known_columns, ["category", "sales"])
    ):
        return IntentResult(
            intent="group_aggregate",
            params={
                "dimension": "category",
                "metric_column": "sales",
                "aggregation": "AVG",
                "metric_label": "average_order_value",
            },
        )

    if (
        "top" in text
        and "category" in text
        and _contains_any(text, ["sales", "revenue"])
        and _has_columns(known_columns, ["category", "sales"])
    ):
        return IntentResult(
            intent="top_n_by_metric",
            params={
                "dimension": "category",
                "metric_column": "sales",
                "aggregation": "SUM",
                "metric_label": "total_sales",
                "limit": _extract_top_n(text, default=5),
            },
        )

    if (
        "region" in text
        and _contains_any(text, ["revenue", "sales"])
        and _has_columns(known_columns, ["region", "sales"])
    ):
        return IntentResult(
            intent="top_n_by_metric",
            params={
                "dimension": "region",
                "metric_column": "sales",
                "aggregation": "SUM",
                "metric_label": "total_revenue",
                "limit": 10,
            },
        )

    if (
        _contains_any(text, ["show", "list", "filter", "where"])
        and _contains_any(text, ["sales", "revenue", "orders"])
        and "west" in text
        and _has_columns(known_columns, ["region"])
    ):
        select_columns = [
            column
            for column in ["order_id", "order_date", "region", "category", "sales"]
            if column in known_columns
        ]
        if select_columns:
            return IntentResult(
                intent="simple_filter",
                params={
                    "select_columns": select_columns,
                    "filter_column": "region",
                    "filter_value": "West",
                    "limit": 25,
                },
            )

    return IntentResult(
        intent="unsupported",
        message=(
            "This question is outside the supported deterministic intents. Try one of the sample prompts or ask about "
            "top performers, grouped averages, counts by dimension, filtered rows, or monthly trends."
        ),
    )
