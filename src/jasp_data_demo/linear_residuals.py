"""1-input OLS regression analysis emitting sparse attached columns + optional summary dataset."""

from __future__ import annotations

import numpy as np
import polars as pl
from pydantic import field_validator

import jasp

from ._common import coerce_single_str


class LinearResidualsOptions(jasp.OptionsModel):
    dependent: str = ""
    predictor: str = ""
    save_residuals: bool = True
    save_fitted: bool = False
    residuals_name: str = "Residuals"
    fitted_name: str = "Fitted"
    create_summary_dataset: bool = False

    @field_validator("dependent", "predictor", mode="before")
    @classmethod
    def _coerce_var(cls, v: object) -> str:
        return coerce_single_str(v)


@jasp.analysis("LinearResiduals")
def linear_residuals(data: jasp.Dataset, opts: LinearResidualsOptions) -> jasp.Report:
    report = jasp.Report()
    if not opts.dependent or not opts.predictor:
        report.callout(
            "missing_vars",
            "Select both a Dependent variable and a Predictor variable to fit the linear model.",
            level="info",
            title="Select Variables",
        )
        return report

    if opts.dependent == opts.predictor:
        raise ValueError("Dependent and Predictor variables must be different columns.")

    view = data.select([opts.dependent, opts.predictor])
    df = view.to_polars(include_row_id=True).drop_nulls()
    n = df.height
    if n < 3:
        raise ValueError(
            f"Need at least 3 complete observations for '{opts.dependent}' and '{opts.predictor}' (got {n})."
        )

    y = df.get_column(opts.dependent).cast(pl.Float64).to_numpy()
    x = df.get_column(opts.predictor).cast(pl.Float64).to_numpy()
    row_ids = df.get_column("__row_id")

    x_mean = float(np.mean(x))
    y_mean = float(np.mean(y))
    ss_xx = float(np.sum((x - x_mean) ** 2))
    if ss_xx <= 0.0:
        raise ValueError(f"Predictor '{opts.predictor}' has zero variance.")

    slope = float(np.sum((x - x_mean) * (y - y_mean)) / ss_xx)
    intercept = y_mean - slope * x_mean
    fitted = intercept + slope * x
    resids = y - fitted

    ss_tot = float(np.sum((y - y_mean) ** 2))
    ss_res = float(np.sum(resids ** 2))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0.0 else 0.0
    rmse = float(np.sqrt(ss_res / (n - 2)))

    report.table(
        "ols_coefficients",
        title=f"Linear Fit ({opts.dependent} ~ {opts.predictor})",
        columns=[
            jasp.TableColumn(key="term", label="Term", type="string"),
            jasp.TableColumn(key="estimate", label="Estimate", type="number"),
        ],
        rows=[
            {"term": "Intercept", "estimate": intercept},
            {"term": opts.predictor, "estimate": slope},
        ],
        footnotes=[{"id": "fit_note", "text": f"N = {n} complete cases, R² = {r2:.4f}, Residual SE = {rmse:.4f}."}],
    )

    if opts.save_residuals:
        col_name = opts.residuals_name.strip() or "Residuals"
        report.output_column(
            "residuals",
            name=col_name,
            values=resids,
            row_ids=row_ids,
            column_type="scale",
            description=f"OLS residuals for {data.display_name(opts.dependent)} ~ {data.display_name(opts.predictor)}",
        )

    if opts.save_fitted:
        col_name = opts.fitted_name.strip() or "Fitted"
        report.output_column(
            "fitted",
            name=col_name,
            values=fitted,
            row_ids=row_ids,
            column_type="scale",
            description=f"OLS fitted values for {data.display_name(opts.dependent)} ~ {data.display_name(opts.predictor)}",
        )

    if opts.create_summary_dataset:
        summary_df = pl.DataFrame(
            {
                "term": ["Intercept", data.display_name(opts.predictor)],
                "estimate": [intercept, slope],
                "r_squared": [r2, r2],
                "rmse": [rmse, rmse],
                "n": [n, n],
            }
        )
        report.output_dataset(
            "fit_summary",
            title=f"Fit Summary ({data.display_name(opts.dependent)})",
            data=summary_df,
            description="Parameter summary table exported as a linked dataset.",
            column_types={
                "term": "nominal",
                "estimate": "scale",
                "r_squared": "scale",
                "rmse": "scale",
                "n": "scale",
            },
        )

    return report
