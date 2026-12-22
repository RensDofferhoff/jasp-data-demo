"""NEO JASP example module showcasing data outputs and generalized custom plot recipes."""

from importlib.resources import files
from pathlib import Path

import jasp

from .custom_plots_demo import (
    CustomPlotsDemoOptions,
    custom_plots_demo,
    draw_demo_density_heatmap,
    draw_demo_fixed_badge,
    draw_demo_path_diagram,
)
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
        "CustomPlotsDemo": custom_plots_demo,
    },
    plot_recipes={
        "demo_path_diagram": draw_demo_path_diagram,
        "demo_density_heatmap": draw_demo_density_heatmap,
        "demo_fixed_badge": draw_demo_fixed_badge,
    },
    isolation="shared",
    ui_dir=_UI_DIR if _UI_DIR.is_dir() else None,
)

__all__ = [
    "MODULE",
    "CustomPlotsDemoOptions",
    "JoinDatasetsOptions",
    "LinearResidualsOptions",
    "SimulateDatasetOptions",
    "custom_plots_demo",
    "draw_demo_density_heatmap",
    "draw_demo_fixed_badge",
    "draw_demo_path_diagram",
    "join_datasets",
    "linear_residuals",
    "simulate_dataset",
]
