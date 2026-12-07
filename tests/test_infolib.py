import io
import math
import unittest
from contextlib import redirect_stdout
from html.parser import HTMLParser

import numpy as np
import pandas as pd

import infolib
from infolib import info
from infolib.infolib import _convert_size, _render_html


class TestInfolib(unittest.TestCase):
    def test_import_does_not_mutate_pandas_display_options(self):
        orig_max_rows = pd.get_option("display.max_rows")
        orig_max_colwidth = pd.get_option("display.max_colwidth")

        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "yy", "zzz"]})
        info(df, display=False, return_tables=True)

        self.assertEqual(pd.get_option("display.max_rows"), orig_max_rows)
        self.assertEqual(pd.get_option("display.max_colwidth"), orig_max_colwidth)

    def test_mixed_dtypes_overview_and_features(self):
        df = pd.DataFrame(
            {
                "dt": pd.date_range("2022-01-01", periods=4, freq="D"),
                "td": [pd.Timedelta(days=i) for i in range(4)],
                "int_col": [1, 2, 2, 4],
                "float_col": [0.1234, 423.231, 0.002, np.nan],
                "nullable_int": pd.array([10, pd.NA, 30, 40], dtype="Int64"),
                "all_nan_nullable": pd.array([pd.NA, pd.NA, pd.NA, pd.NA], dtype="Float64"),
                "all_nan_float": [np.nan, np.nan, np.nan, np.nan],
                "cat_col": pd.Categorical(["a", "bb", "bb", np.nan]),
                "str_col": ["alpha", "beta", None, "gamma!"],
                "all_nan_obj": pd.Series([None, None, None, None], dtype="object"),
                "bool_col": [False, True, False, False],
            }
        )

        tables = info(df, display=False, return_tables=True)
        self.assertIsNotNone(tables)
        overview = tables["overview"]
        numeric = tables["numeric"]
        other = tables["other"]
        sample = tables["sample"]

        self.assertEqual(overview.loc["dataframe", "columns"], 11)
        self.assertEqual(overview.loc["dataframe", "rows"], 4)
        self.assertEqual(
            overview.loc["dataframe", "rows_without_NaN"]
            + overview.loc["dataframe", "rows_with_NaN"],
            4,
        )
        self.assertEqual(overview.loc["dataframe", "rows_duplicate"], 0)
        self.assertEqual(overview.loc["dataframe", "rows_unique"], 4)
        self.assertEqual(len(sample), 3)

        # Numeric columns include standard + nullable numeric dtypes, not bool
        for col in ("int_col", "float_col", "nullable_int", "all_nan_nullable", "all_nan_float"):
            self.assertIn(col, numeric.index)
        self.assertNotIn("bool_col", numeric.index)

        # All-NaN numeric columns produce NaN stats without raising
        self.assertTrue(math.isnan(numeric.loc["all_nan_nullable", "mean"]))
        self.assertTrue(math.isnan(numeric.loc["all_nan_float", "mean"]))

        # All-NaN object column does not crash on value_counts / min_len / max_len
        self.assertIn("all_nan_obj", other.index)
        self.assertEqual(other.loc["all_nan_obj", "freq"], 0)
        self.assertTrue(pd.isna(other.loc["all_nan_obj", "top"]))
        self.assertTrue(pd.isna(other.loc["all_nan_obj", "min_len"]))
        self.assertTrue(pd.isna(other.loc["all_nan_obj", "max_len"]))

        # min_len / max_len ignore NaN values (e.g., "None" / "nan" is NOT counted)
        self.assertEqual(other.loc["str_col", "min_len"], 4)  # "beta"
        self.assertEqual(other.loc["str_col", "max_len"], 6)  # "gamma!"
        self.assertEqual(other.loc["cat_col", "min_len"], 1)  # "a"
        self.assertEqual(other.loc["cat_col", "max_len"], 2)  # "bb"
        self.assertEqual(other.loc["cat_col", "top"], "bb")
        self.assertEqual(other.loc["cat_col", "freq"], 2)

    def test_small_dataframes_do_not_crash_on_sample(self):
        for n_rows in (1, 2):
            df = pd.DataFrame({"x": list(range(n_rows)), "y": ["a"] * n_rows})
            tables = info(df, display=False, return_tables=True)
            self.assertEqual(len(tables["sample"]), n_rows)

    def test_empty_dataframe(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            res = info(pd.DataFrame())
        self.assertIsNone(res)
        self.assertIn("empty", buf.getvalue().lower())

        df_cols_only = pd.DataFrame(columns=["a", "b"])
        tables = info(df_cols_only, display=False, return_tables=True)
        self.assertTrue(tables["overview"].empty)
        self.assertTrue(tables["sample"].empty)

    def test_non_dataframe_input(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            res = info(["a", "b", 1, 3])
        self.assertIsNone(res)
        self.assertIn("pandas.DataFrame", buf.getvalue())

    def test_named_index_multiindex_and_reserved_column_names(self):
        # Named index should NOT be turned into an extra column
        df_named = pd.DataFrame(
            {"index": [1, 2, 3], "level_0": ["a", "b", "c"], "risk_level_1": [4, 5, 6]},
            index=pd.Index(["r1", "r2", "r3"], name="custom_id"),
        )
        tables = info(df_named, display=False, return_tables=True)
        self.assertEqual(tables["overview"].loc["dataframe", "columns"], 3)
        self.assertIn("index", tables["numeric"].index)
        self.assertIn("risk_level_1", tables["numeric"].index)
        self.assertIn("level_0", tables["other"].index)
        self.assertNotIn("custom_id", tables["other"].index)

        # MultiIndex rows should NOT drop user columns matching "level_*"
        mi = pd.MultiIndex.from_tuples([("a", 1), ("a", 2), ("b", 1)])
        df_mi = pd.DataFrame({"level_user": [10, 20, 30], "val": ["x", "y", "z"]}, index=mi)
        tables_mi = info(df_mi, display=False, return_tables=True)
        self.assertEqual(tables_mi["overview"].loc["dataframe", "columns"], 2)
        self.assertIn("level_user", tables_mi["numeric"].index)
        self.assertIn("val", tables_mi["other"].index)

    def test_non_string_and_duplicate_column_names(self):
        df_int_cols = pd.DataFrame([[1, "a"], [2, "b"], [3, "c"]], columns=[0, 1])
        tables = info(df_int_cols, display=False, return_tables=True)
        self.assertEqual(tables["overview"].loc["dataframe", "columns"], 2)
        self.assertIn(0, tables["numeric"].index)
        self.assertIn(1, tables["other"].index)

        df_tuple_cols = pd.DataFrame(
            [[1, "a"], [2, "b"]],
            columns=pd.MultiIndex.from_tuples([("g1", "num"), ("g1", "txt")]),
        )
        tables_tuple = info(df_tuple_cols, display=False, return_tables=True)
        self.assertEqual(tables_tuple["overview"].loc["dataframe", "columns"], 2)

        df_dup_cols = pd.DataFrame([[1, 2], [3, 4]], columns=["dup", "dup"])
        tables_dup = info(df_dup_cols, display=False, return_tables=True)
        self.assertEqual(tables_dup["overview"].loc["dataframe", "columns"], 2)
        self.assertEqual(len(tables_dup["numeric"]), 2)

    def test_special_dtypes_interval_complex_and_unhashable_cells(self):
        df = pd.DataFrame(
            {
                "interval_col": pd.interval_range(start=0, end=3),
                "complex_col": [1 + 2j, 3 + 4j, 5 + 6j],
                "list_col": [[1, 2], [3], [1, 2]],
            }
        )
        tables = info(df, display=False, return_tables=True)
        # None of these should crash or be misclassified as numeric
        self.assertTrue(tables["numeric"].empty)
        self.assertEqual(len(tables["other"]), 3)
        self.assertTrue(pd.isna(tables["overview"].loc["dataframe", "rows_duplicate"]))
        self.assertTrue(pd.isna(tables["other"].loc["list_col", "unique"]))

    def test_duplicate_and_nan_row_counts(self):
        df = pd.DataFrame(
            {
                "a": [1, 1, 2, np.nan],
                "b": ["x", "x", "y", "z"],
            }
        )
        tables = info(df, display=False, return_tables=True)
        ov = tables["overview"].loc["dataframe"]
        self.assertEqual(ov["rows"], 4)
        self.assertEqual(ov["rows_duplicate"], 1)
        self.assertEqual(ov["rows_unique"], 3)
        self.assertEqual(ov["rows_with_NaN"], 1)
        self.assertEqual(ov["rows_without_NaN"], 3)

    def test_html_rendering_does_not_corrupt_tags_or_table_text(self):
        df = pd.DataFrame({"table_id": ["portable", "vegetable", "table"]})
        rendered = _render_html([("Overview <script>alert(1)</script>", df)])
        self.assertNotIn("</table style=", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("<td>portable</td>", rendered)
        self.assertIn("<td>vegetable</td>", rendered)
        self.assertIn("<td>table</td>", rendered)
        self.assertIn("overflow-x:auto", rendered)
        self.assertIn("max-width:100%", rendered)

    def test_html_tag_balance_and_max_colwidth_truncation(self):
        class TagChecker(HTMLParser):
            def __init__(self):
                super().__init__()
                self.stack = []
                self.errors = []

            def handle_starttag(self, tag, attrs):
                if tag not in ("br", "hr", "img", "input", "col"):
                    self.stack.append(tag)

            def handle_endtag(self, tag):
                if not self.stack or self.stack[-1] != tag:
                    self.errors.append(f"Mismatched </{tag}>")
                else:
                    self.stack.pop()

        long_list = list(range(40))
        long_dict = {f"key_{i}": i for i in range(15)}
        df = pd.DataFrame(
            {
                "<b>hdr</b>": [1, 2, 3],
                "lists": [long_list, ["</td></table>"], []],
                "dicts": [long_dict, {"a": "<table>"}, None],
                "tuples": [tuple(range(30)), ("a", "b"), ("c", "d")],
            }
        )

        tables = info(df, display=False, return_tables=True)
        sections = [(k, v) for k, v in tables.items() if not v.empty]

        # Default max_colwidth=50 truncates huge lists/dicts/tuples
        html_truncated = _render_html(sections)
        checker = TagChecker()
        checker.feed(html_truncated)
        self.assertEqual(checker.errors, [])
        self.assertEqual(checker.stack, [])
        self.assertNotIn("</td></table>", html_truncated)
        self.assertIn("...", html_truncated)
        self.assertNotIn("'key_14': 14", html_truncated)

        # max_colwidth=None allows full untruncated rendering when requested
        html_full = _render_html(sections, max_colwidth=None)
        self.assertIn("'key_14': 14", html_full)

        # Terminal output also respects max_colwidth
        buf = io.StringIO()
        with redirect_stdout(buf):
            info(df, max_colwidth=30)
        self.assertIn("...", buf.getvalue())
        self.assertNotIn("'key_14': 14", buf.getvalue())

    def test_terminal_text_output(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        buf = io.StringIO()
        with redirect_stdout(buf):
            res = info(df)
        self.assertIsNone(res)
        out = buf.getvalue()
        self.assertIn("Overview of dataframe", out)
        self.assertIn("Numeric Features", out)
        self.assertIn("Other Features", out)
        self.assertIn("Sample of dataframe", out)

    def test_convert_size(self):
        self.assertEqual(_convert_size(0), "0 B")
        self.assertEqual(_convert_size(-5), "0 B")
        self.assertEqual(_convert_size(512), "512.0 B")
        self.assertEqual(_convert_size(1024), "1.0 KB")
        self.assertEqual(_convert_size(1024**12), f"{round((1024**12) / (1024**8), 2)} YB")

    def test_version_exposed(self):
        self.assertEqual(infolib.__version__, "1.0.0")


if __name__ == "__main__":
    unittest.main()
