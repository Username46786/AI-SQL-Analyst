import matplotlib.pyplot as plt
import pandas as pd


def _first_numeric_column(dataframe: pd.DataFrame) -> str | None:
    numeric_columns = dataframe.select_dtypes(include="number").columns.tolist()
    return numeric_columns[0] if numeric_columns else None


def create_chart(chart_type: str, dataframe: pd.DataFrame, title: str):
    if dataframe.empty or len(dataframe.columns) < 2:
        return None

    value_column = _first_numeric_column(dataframe)
    if value_column is None:
        return None

    label_column = dataframe.columns[0]

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(9, 4.8))

    if chart_type == "bar":
        ax.bar(dataframe[label_column].astype(str), dataframe[value_column], color="#0f766e")
        ax.tick_params(axis="x", rotation=25)
        ax.set_xlabel(label_column.replace("_", " ").title())
        ax.set_ylabel(value_column.replace("_", " ").title())
    elif chart_type == "line":
        x_values = pd.to_datetime(dataframe[label_column], errors="coerce")
        if x_values.isna().all():
            plt.close(fig)
            return None
        ax.plot(x_values, dataframe[value_column], color="#1f77b4", linewidth=2.5, marker="o")
        ax.set_xlabel(label_column.replace("_", " ").title())
        ax.set_ylabel(value_column.replace("_", " ").title())
    else:
        plt.close(fig)
        return None

    ax.set_title(title)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    return fig
