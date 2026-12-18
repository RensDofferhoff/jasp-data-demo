"""2-input named-slot dataset join analysis (`JoinDatasets`)."""

from __future__ import annotations

from typing import Literal

import polars as pl
from pydantic import field_validator

import jasp

from ._common import coerce_single_str

JoinHow = Literal["inner", "left", "right", "full"]


class JoinDatasetsOptions(jasp.OptionsModel):
    left_key: str = ""
    right_key: str = ""
    how: JoinHow = "inner"
    output_title: str = "Joined Dataset"
    right_suffix: str = "_right"
    attach_match_flag: bool = False

    @field_validator("left_key", "right_key", mode="before")
    @classmethod
    def _coerce_key(cls, v: object) -> str:
        return coerce_single_str(v)


def _align_join_key_dtypes(
    ldf: pl.DataFrame,
    rdf: pl.DataFrame,
    left_key: str,
    right_key: str,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Align join key dtypes cleanly when joining e.g. Int64 with Float64 or String."""
    lt = ldf.schema[left_key]
    rt = rdf.schema[right_key]
    if lt == rt:
        return ldf, rdf
    if lt.is_numeric() and rt.is_numeric():
        return (
            ldf.with_columns(pl.col(left_key).cast(pl.Float64)),
            rdf.with_columns(pl.col(right_key).cast(pl.Float64)),
        )
    return (
        ldf.with_columns(pl.col(left_key).cast(pl.Utf8)),
        rdf.with_columns(pl.col(right_key).cast(pl.Utf8)),
    )


@jasp.analysis("JoinDatasets")
def join_datasets(
    datasets: dict[str, jasp.Dataset],
    opts: JoinDatasetsOptions,
) -> jasp.Report:
    report = jasp.Report()

    left = datasets.get("left")
    right = datasets.get("right")
    if left is None or right is None:
        report.callout(
            "missing_datasets",
            "Bind both a Left dataset and a Right dataset to join.",
            level="info",
            title="Select Input Datasets",
        )
        return report

    if not opts.left_key or not opts.right_key:
        report.callout(
            "missing_keys",
            "Select a join key variable from both the Left dataset and the Right dataset.",
            level="info",
            title="Select Join Keys",
        )
        return report

    left_key_disp = left.display_name(opts.left_key)
    right_key_disp = right.display_name(opts.right_key)

    ldf = left.to_polars(display_names=True)
    rdf = right.to_polars(display_names=True)

    if left_key_disp not in ldf.columns:
        raise KeyError(f"Left key '{left_key_disp}' not found in Left dataset.")
    if right_key_disp not in rdf.columns:
        raise KeyError(f"Right key '{right_key_disp}' not found in Right dataset.")

    ldf_aligned, rdf_aligned = _align_join_key_dtypes(ldf, rdf, left_key_disp, right_key_disp)
    suffix = opts.right_suffix or "_right"
    joined = ldf_aligned.join(
        rdf_aligned,
        left_on=left_key_disp,
        right_on=right_key_disp,
        how=opts.how,
        suffix=suffix,
    )

    report.table(
        "join_summary",
        title=f"Dataset Join ({opts.how.capitalize()})",
        columns=[
            jasp.TableColumn(key="dataset", label="Table", type="string"),
            jasp.TableColumn(key="join_key", label="Join Key", type="string"),
            jasp.TableColumn(key="rows", label="Rows", type="int"),
            jasp.TableColumn(key="cols", label="Columns", type="int"),
        ],
        rows=[
            {"dataset": "Left", "join_key": opts.left_key, "rows": ldf.height, "cols": ldf.width},
            {"dataset": "Right", "join_key": opts.right_key, "rows": rdf.height, "cols": rdf.width},
            {"dataset": "Joined output", "join_key": f"{opts.left_key} = {opts.right_key}", "rows": joined.height, "cols": joined.width},
        ],
    )

    out_title = opts.output_title.strip() or "Joined Dataset"
    report.output_dataset(
        "joined",
        title=out_title,
        data=joined,
        description=f"{opts.how.capitalize()} join on {left_key_disp} = {right_key_disp} ({joined.height} rows, {joined.width} columns).",
        commit="manual",
    )

    if opts.attach_match_flag:
        left_key_frame = left.select([opts.left_key]).to_polars(include_row_id=True)
        right_key_vals = set(
            rdf_aligned.get_column(right_key_disp).drop_nulls().to_list()
        )
        left_aligned_col = ldf_aligned.get_column(left_key_disp).to_list()
        matched_vals = [
            "Matched" if (v is not None and v in right_key_vals) else "Unmatched"
            for v in left_aligned_col
        ]
        report.output_column(
            "left_matched",
            name="Has Match",
            values=matched_vals,
            row_ids=left_key_frame.get_column("__row_id"),
            target="left",
            column_type="nominal",
            levels=["Matched", "Unmatched"],
            description=f"Whether '{left_key_disp}' matched a key in the Right dataset ('{right_key_disp}').",
            commit="manual",
        )

    return report
