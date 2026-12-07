from __future__ import annotations

import html
import math
from typing import Any, Sequence

import pandas as pd

REPO_URL = "https://github.com/AntonelloManenti/infolib"
_SIZE_UNITS = ("B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB")


def _convert_size(size_bytes: int) -> str:
    if size_bytes <= 0:
        return "0 B"
    index = min(int(math.floor(math.log(size_bytes, 1024))), len(_SIZE_UNITS) - 1)
    power = math.pow(1024, index)
    scaled = round(size_bytes / power, 2)
    return f"{scaled} {_SIZE_UNITS[index]}"


def _safe_round(value: Any, ndigits: int = 3) -> float:
    if pd.isna(value):
        return float("nan")
    return round(float(value), ndigits)


def _is_numeric_series(series: pd.Series) -> bool:
    return bool(
        pd.api.types.is_numeric_dtype(series)
        and not pd.api.types.is_bool_dtype(series)
        and not pd.api.types.is_complex_dtype(series)
    )


def _in_notebook() -> bool:
    try:
        from IPython import get_ipython
    except ImportError:
        return False

    shell = get_ipython()
    if shell is None:
        return False
    return shell.__class__.__name__ in {"ZMQInteractiveShell", "Shell"} or hasattr(
        shell, "kernel"
    )


def _truncate_value(value: Any, max_colwidth: int) -> Any:
    if value is None or isinstance(value, (int, float, bool)):
        return value
    if not isinstance(value, (list, dict, tuple, set)):
        try:
            if pd.isna(value):
                return value
        except (TypeError, ValueError):
            pass
    text = str(value)
    if len(text) <= max_colwidth:
        return value
    keep = max(max_colwidth - 3, 1)
    return text[:keep] + "..."


def _truncate_df(df: pd.DataFrame, max_colwidth: int | None) -> pd.DataFrame:
    if max_colwidth is None or df.empty:
        return df

    cols: list[pd.Series] = []
    changed = False
    for pos in range(df.shape[1]):
        series = df.iloc[:, pos]
        if _is_numeric_series(series) or pd.api.types.is_bool_dtype(series):
            cols.append(series)
            continue
        values = series.tolist()
        truncated = [_truncate_value(v, max_colwidth) for v in values]
        if any(t is not orig for orig, t in zip(values, truncated)):
            cols.append(
                pd.Series(truncated, index=df.index, name=series.name, dtype="object")
            )
            changed = True
        else:
            cols.append(series)

    if not changed:
        return df

    result = pd.concat(cols, axis=1)
    result.columns = df.columns
    result.index = df.index
    return result


def _render_html(
    sections: Sequence[tuple[str, pd.DataFrame]],
    *,
    max_colwidth: int | None = 50,
) -> str:
    blocks: list[str] = []
    with pd.option_context("display.max_rows", 999, "display.max_colwidth", max_colwidth):
        for title, df in sections:
            safe_title = html.escape(str(title))
            display_df = _truncate_df(df, max_colwidth)
            blocks.append(
                '<div style="flex:0 1 auto; max-width:100%; overflow-x:auto; box-sizing:border-box;">'
                f'<h3 style="margin:0 0 8px 0;">{safe_title}</h3>'
                f"{display_df.to_html()}"
                "</div>"
            )
    return (
        '<div style="display:flex; flex-wrap:wrap; align-items:flex-start; gap:16px;">'
        + "".join(blocks)
        + "</div>"
    )


def _display_tables(
    sections: Sequence[tuple[str, pd.DataFrame]],
    *,
    max_colwidth: int | None = 50,
) -> None:
    if _in_notebook():
        from IPython.display import display_html

        display_html(_render_html(sections, max_colwidth=max_colwidth), raw=True)
        return

    with pd.option_context("display.max_rows", 999, "display.max_colwidth", max_colwidth):
        for title, df in sections:
            display_df = _truncate_df(df, max_colwidth)
            print(f"\n{title}")
            print(display_df.to_string())


def _build_overview(dataframe: pd.DataFrame) -> pd.DataFrame:
    rows = len(dataframe)
    rows_with_nan = int(dataframe.isna().any(axis=1).sum())
    rows_without_nan = rows - rows_with_nan

    try:
        rows_duplicate: Any = int(dataframe.duplicated().sum())
        rows_unique: Any = rows - rows_duplicate
    except TypeError:
        rows_duplicate = pd.NA
        rows_unique = pd.NA

    memory_bytes = int(dataframe.memory_usage(deep=True, index=True).sum())

    overview = pd.DataFrame(
        {
            "columns": [dataframe.shape[1]],
            "rows": [rows],
            "rows_without_NaN": [rows_without_nan],
            "rows_with_NaN": [rows_with_nan],
            "rows_duplicate": [rows_duplicate],
            "rows_unique": [rows_unique],
            "memory_usage": [_convert_size(memory_bytes)],
        },
        index=["dataframe"],
    )
    overview.index.name = None
    return overview


def _build_feature_tables(dataframe: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    num_names: list[Any] = []
    num_data: dict[str, list[Any]] = {
        "dtypes": [],
        "not_NaN": [],
        "NaN": [],
        "unique": [],
        "mean": [],
        "std": [],
        "min": [],
        "max": [],
        "25%": [],
        "50%": [],
        "75%": [],
    }

    cat_names: list[Any] = []
    cat_data: dict[str, list[Any]] = {
        "dtypes": [],
        "not_NaN": [],
        "NaN": [],
        "unique": [],
        "top": [],
        "freq": [],
        "min_len": [],
        "max_len": [],
    }

    for pos in range(dataframe.shape[1]):
        col_name = dataframe.columns[pos]
        series = dataframe.iloc[:, pos]
        not_nan = int(series.count())
        nan_count = int(series.isna().sum())

        if _is_numeric_series(series):
            num_names.append(col_name)
            num_data["dtypes"].append(series.dtype)
            num_data["not_NaN"].append(not_nan)
            num_data["NaN"].append(nan_count)
            num_data["unique"].append(int(series.nunique()))

            if not_nan == 0:
                for stat_col in ("mean", "std", "min", "max", "25%", "50%", "75%"):
                    num_data[stat_col].append(float("nan"))
            else:
                num_data["mean"].append(_safe_round(series.mean()))
                num_data["std"].append(_safe_round(series.std()))
                num_data["min"].append(_safe_round(series.min()))
                num_data["max"].append(_safe_round(series.max()))
                num_data["25%"].append(_safe_round(series.quantile(0.25)))
                num_data["50%"].append(_safe_round(series.quantile(0.5)))
                num_data["75%"].append(_safe_round(series.quantile(0.75)))
        else:
            cat_names.append(col_name)
            cat_data["dtypes"].append(series.dtype)
            cat_data["not_NaN"].append(not_nan)
            cat_data["NaN"].append(nan_count)

            try:
                unique_count: Any = int(series.nunique())
            except TypeError:
                unique_count = pd.NA
            cat_data["unique"].append(unique_count)

            try:
                counts = series.value_counts(dropna=True)
                if counts.empty:
                    top_val: Any = float("nan")
                    freq_val: Any = 0
                else:
                    top_val = counts.index[0]
                    freq_val = int(counts.iloc[0])
            except TypeError:
                top_val = pd.NA
                freq_val = pd.NA

            cat_data["top"].append(top_val)
            cat_data["freq"].append(freq_val)

            non_null = series.dropna()
            if non_null.empty:
                cat_data["min_len"].append(float("nan"))
                cat_data["max_len"].append(float("nan"))
            else:
                lengths = non_null.astype(str).str.len()
                cat_data["min_len"].append(int(lengths.min()))
                cat_data["max_len"].append(int(lengths.max()))

    numerical_df = pd.DataFrame(
        num_data, index=pd.Index(num_names, tupleize_cols=False)
    )
    numerical_df.index.name = None

    categorical_df = pd.DataFrame(
        cat_data, index=pd.Index(cat_names, tupleize_cols=False)
    )
    categorical_df.index.name = None

    return numerical_df, categorical_df


def info(
    dataframe: pd.DataFrame,
    *,
    sample_size: int = 3,
    max_colwidth: int | None = 50,
    display: bool = True,
    return_tables: bool = False,
) -> dict[str, pd.DataFrame] | None:
    """Display a statistical overview of a pandas DataFrame.

    Parameters
    ----------
    dataframe : pd.DataFrame
        Input pandas DataFrame to inspect.
    sample_size : int, default 3
        Number of random sample rows to display (capped at the DataFrame length).
    max_colwidth : int or None, default 50
        Maximum displayed character width per cell (prevents long lists, dicts,
        or strings from overflowing the table layout). Pass ``None`` for unlimited.
    display : bool, default True
        If True, render HTML tables in Jupyter/Colab or formatted text in terminals.
    return_tables : bool, default False
        If True, return a dictionary with ``overview``, ``numeric``, ``other``,
        and ``sample`` DataFrames.
    """
    if not isinstance(dataframe, pd.DataFrame):
        print(
            "This function expects a pandas.DataFrame argument.\n"
            f"{type(dataframe)} is not a valid argument.\n\n"
            f"For more info about info() visit {REPO_URL}"
        )
        return None

    if dataframe.empty:
        if display:
            _display_tables(
                [("Warning! Your pandas.DataFrame is empty", dataframe)],
                max_colwidth=max_colwidth,
            )
            print(f"\nFor more info about info() visit {REPO_URL}")
        if return_tables:
            return {
                "overview": pd.DataFrame(),
                "numeric": pd.DataFrame(),
                "other": pd.DataFrame(),
                "sample": dataframe.copy(),
            }
        return None

    overview_df = _build_overview(dataframe)
    numerical_df, categorical_df = _build_feature_tables(dataframe)

    effective_sample = min(max(sample_size, 0), len(dataframe))
    sample_df = dataframe.sample(effective_sample) if effective_sample > 0 else dataframe.iloc[:0]

    sections: list[tuple[str, pd.DataFrame]] = [("Overview of dataframe", overview_df)]
    if not numerical_df.empty:
        sections.append(("Numeric Features", numerical_df))
    if not categorical_df.empty:
        cat_title = "Other Features" if not numerical_df.empty else "Features"
        sections.append((cat_title, categorical_df))
    if effective_sample > 0:
        sections.append(("Sample of dataframe", sample_df))

    if display:
        _display_tables(sections, max_colwidth=max_colwidth)

    if return_tables:
        return {
            "overview": overview_df,
            "numeric": numerical_df,
            "other": categorical_df,
            "sample": sample_df,
        }
    return None
