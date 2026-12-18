"""NEO JASP example module showcasing 0-input, 1-input, and 2-input named-slot data outputs."""

from importlib.resources import files
from pathlib import Path

import jasp

from .join_datasets import JoinDatasetsOptions, join_datasets
from .linear_residuals import LinearResidualsOptions, linear_residuals
from .simulate import SimulateDatasetOptions, simulate_dataset

_UI_DIR = Path(str(files("jasp_data_demo") / "jaspDataDemoNeo"))

MODULE = jasp.JaspModule(
    name="jaspDataDemoNeo",
    version="0.1.0",
    analyses={
        "SimulateDataset": simulate_dataset,
        "LinearResiduals": linear_residuals,
        "JoinDatasets": join_datasets,
    },
    isolation="shared",
    ui_dir=_UI_DIR if _UI_DIR.is_dir() else None,
)

__all__ = [
    "MODULE",
    "JoinDatasetsOptions",
    "LinearResidualsOptions",
    "SimulateDatasetOptions",
    "join_datasets",
    "linear_residuals",
    "simulate_dataset",
]
