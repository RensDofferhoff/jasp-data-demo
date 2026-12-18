"""0-input dataset generator analysis (`SimulateDataset`)."""

from __future__ import annotations

import numpy as np
import polars as pl
from pydantic import Field

import jasp


class SimulateDatasetOptions(jasp.OptionsModel):
    n_rows: int = Field(default=50, ge=5, le=100_000)
    intercept: float = 2.0
    slope: float = 1.5
    treatment_effect: float = 0.8
    noise_sd: float = Field(default=1.0, ge=0.0)
    seed: int = 42
    dataset_title: str = "Simulated Data"


@jasp.analysis("SimulateDataset")
def simulate_dataset(opts: SimulateDatasetOptions) -> jasp.Report:
    report = jasp.Report()
    rng = np.random.default_rng(opts.seed)
    n = int(opts.n_rows)

    ids = np.arange(1, n + 1, dtype=np.int64)
    groups = np.where(np.arange(n) % 2 == 0, "Control", "Treatment")
    x = rng.normal(0.0, 1.0, size=n)
    noise = rng.normal(0.0, float(opts.noise_sd), size=n)
    bump = np.where(groups == "Treatment", float(opts.treatment_effect), 0.0)
    y = float(opts.intercept) + float(opts.slope) * x + bump + noise

    df = pl.DataFrame(
        {
            "id": ids,
            "group": groups.tolist(),
            "x": x,
            "y": y,
        }
    )

    title = opts.dataset_title.strip() or "Simulated Data"
    report.table(
        "sim_summary",
        title="Simulated Dataset Summary",
        columns=[
            jasp.TableColumn(key="variable", label="Variable", type="string"),
            jasp.TableColumn(key="n", label="N", type="int"),
            jasp.TableColumn(key="mean", label="Mean", type="number"),
            jasp.TableColumn(key="sd", label="SD", type="number"),
        ],
        rows=[
            {"variable": "x", "n": n, "mean": float(np.mean(x)), "sd": float(np.std(x, ddof=1))},
            {"variable": "y", "n": n, "mean": float(np.mean(y)), "sd": float(np.std(y, ddof=1))},
        ],
        footnotes=[{"id": "seed_note", "text": f"Generated {n} rows with seed = {opts.seed}."}],
    )

    report.output_dataset(
        "simulated",
        title=title,
        data=df,
        description=f"Synthetic linear dataset (n={n}, intercept={opts.intercept}, slope={opts.slope}, seed={opts.seed}).",
        column_types={"id": "nominal", "group": "nominal", "x": "scale", "y": "scale"},
        levels={"group": ["Control", "Treatment"]},
        column_descriptions={
            "id": "Row identifier (1..N)",
            "group": "Experimental condition",
            "x": "Standard normal predictor",
            "y": "Simulated linear outcome",
        },
    )
    return report
