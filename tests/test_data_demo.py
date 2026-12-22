"""Unit, D11-encoded, and live multi-process orchestrator E2E tests for `jasp-data-demo`."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

import polars as pl
import pynng
import pytest

import jasp
from jasp.worker import pack_frame, run_worker, unpack_frame

from jasp_data_demo import (
    MODULE,
    custom_plots_demo,
    join_datasets,
    linear_residuals,
    simulate_dataset,
)

REPO_ROOT = Path(__file__).resolve().parents[4]


def _find_orchestrator_bins() -> tuple[Path, Path]:
    for profile in ("debug", "release"):
        orch = REPO_ROOT / "orchestrator" / "target" / profile / "jasp-orchestrator"
        data_bin = REPO_ROOT / "orchestrator" / "target" / profile / "jasp-data-runner"
        if orch.is_file() and data_bin.is_file():
            return orch, data_bin
    pytest.skip("jasp-orchestrator / jasp-data-runner binaries not built")


def _recv_until(
    sock: pynng.Pair1,
    predicate: Any,
    timeout_s: float = 15.0,
) -> tuple[dict[str, Any], bytes]:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            raw = sock.recv()
        except pynng.Timeout:
            continue
        msg, tail = unpack_frame(raw)
        if predicate(msg):
            return msg, tail
    raise TimeoutError("Timed out waiting for orchestrator message")


def test_module_contract_and_qml_options() -> None:
    warnings = jasp.testing.assert_valid_module(MODULE, check_qml_options=True)
    assert warnings == []
    assert simulate_dataset.__jasp_analysis__.input_mode == "none"
    assert linear_residuals.__jasp_analysis__.input_mode == "single"
    assert join_datasets.__jasp_analysis__.input_mode == "multi"
    assert custom_plots_demo.__jasp_analysis__.input_mode == "none"


def test_custom_plots_demo_unit(tmp_path: Path) -> None:
    out = jasp.run_analysis(
        custom_plots_demo,
        None,
        {"nPoints": 120, "correlation": 0.7, "seed": 9},
        output_dir=tmp_path,
    )
    nodes = {n.id: n for n in out.document.nodes}
    assert set(nodes) >= {"recipe_summary", "path_diagram", "density_heatmap", "fixed_badge"}

    svg_node = nodes["path_diagram"]
    assert isinstance(svg_node, jasp.CustomPlotNode)
    assert svg_node.format == "svg"
    assert svg_node.recipe is not None and svg_node.recipe.resizable is True
    assert (tmp_path / svg_node.asset).read_text(encoding="utf-8").startswith("<svg")

    png_node = nodes["density_heatmap"]
    assert isinstance(png_node, jasp.CustomPlotNode)
    assert png_node.format == "png"
    assert png_node.recipe is not None and png_node.recipe.resizable is True
    assert png_node.recipe.dataRefs is not None and "points" in png_node.recipe.dataRefs
    assert (tmp_path / png_node.asset).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

    badge_node = nodes["fixed_badge"]
    assert isinstance(badge_node, jasp.CustomPlotNode)
    assert badge_node.recipe is not None and badge_node.recipe.resizable is False


def test_simulate_dataset_unit() -> None:
    res = jasp.testing.run(
        simulate_dataset,
        None,
        {"nRows": 24, "intercept": 1.0, "slope": 2.5, "seed": 7, "datasetTitle": "Sim 24"},
    )
    df = res.output_dataset("simulated")
    assert df.height == 24
    assert df.columns == ["id", "group", "x", "y"]
    assert res.data_outputs is not None
    assert res.data_outputs["datasets"][0]["title"] == "Sim 24"
    card = res.node("output_dataset/simulated")
    assert isinstance(card, jasp.DatasetOutputNode)
    assert card.rows == 24 and card.cols == 4


def test_linear_residuals_sparse_encoded_and_qml_wrapped() -> None:
    raw = {
        "Response (Y)": [2.0, None, 6.0, 8.0, 10.0],
        "Dose (X)": [1.0, 2.0, 3.0, 4.0, 5.0],
    }
    res = jasp.testing.run(
        linear_residuals,
        raw,
        {
            "dependent": {"value": "Response (Y)", "types": "scale"},
            "predictor": {"value": "Dose (X)", "types": "scale"},
            "saveResiduals": True,
            "saveFitted": True,
            "createSummaryDataset": True,
        },
        encoded=True,
    )
    # Row 1 has null Y, so sparse __row_id skips index 1.
    resid_frame = res.output_column_frame("residuals")
    assert resid_frame.get_column("__row_id").to_list() == [0, 2, 3, 4]
    assert all(abs(v) < 1e-9 for v in resid_frame.get_column("value").to_list())

    fitted_frame = res.output_column_frame("fitted")
    assert fitted_frame.get_column("__row_id").to_list() == [0, 2, 3, 4]
    assert fitted_frame.get_column("value").to_list() == pytest.approx([2.0, 6.0, 8.0, 10.0])

    summary_df = res.output_dataset("fit_summary")
    assert summary_df.height == 2
    assert summary_df.get_column("term").to_list() == ["Intercept", "Dose (X)"]


def test_join_datasets_named_slots_encoded_and_match_flag() -> None:
    left_tbl = {"Subject ID": [1, 2, 3, 4], "Score": [10.0, 20.0, 30.0, 40.0]}
    right_tbl = {"Participant": [2.0, 4.0, 5.0], "Group": ["A", "B", "C"]}

    res = jasp.testing.run(
        join_datasets,
        {"left": left_tbl, "right": right_tbl},
        {
            "leftKey": {"value": "Subject ID", "types": "nominal"},
            "rightKey": {"value": "Participant", "types": "scale"},
            "how": "left",
            "outputTitle": "Merged Scores",
            "attachMatchFlag": True,
        },
        encoded=True,
    )
    assert res.data_outputs is not None
    assert res.data_outputs["datasets"][0]["commit"] == "manual"
    assert res.data_outputs["columns"][0]["commit"] == "manual"
    joined = res.output_dataset("joined")
    assert joined.height == 4
    assert "Group" in joined.columns
    assert joined.get_column("Group").to_list() == [None, "A", None, "B"]

    matched_frame = res.output_column_frame("left_matched")
    assert matched_frame.get_column("__row_id").to_list() == [0, 1, 2, 3]
    assert matched_frame.get_column("value").to_list() == [
        "Unmatched",
        "Matched",
        "Unmatched",
        "Matched",
    ]
    tbl = res.table("join_summary")
    assert tbl.rows is not None
    assert tbl.rows[0]["join_key"] == "Subject ID"
    assert tbl.rows[1]["join_key"] == "Participant"


def test_data_demo_full_stack_live_orchestrator_e2e() -> None:
    """Live multi-process E2E: SimulateDataset (0-in) -> LinearResiduals (1-in) -> JoinDatasets (2-in)."""
    orch_bin, _data_bin = _find_orchestrator_bins()

    with tempfile.TemporaryDirectory(prefix="jasp-demo-e2e-") as td:
        root = Path(td)
        fe_ctrl_url = f"ipc://{root / 'fe-ctrl.sock'}"
        wk_ctrl_url = f"ipc://{root / 'wk-ctrl.sock'}"
        orch_root = root / "orch"
        orch_root.mkdir()

        env = os.environ.copy()
        env.update(
            {
                "JASP_ORCH_URL": fe_ctrl_url,
                "JASP_ORCH_WORKER_URL": wk_ctrl_url,
                "JASP_ORCH_DIR_ROOT": str(orch_root),
                "JASP_ORCH_PREWARM": "0",
                "JASP_ORCH_MAX_RUNNERS": "0",
            }
        )
        orch_proc = subprocess.Popen(
            [str(orch_bin)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        registered = threading.Event()
        worker_thread: threading.Thread | None = None
        fe_chan: pynng.Pair1 | None = None
        try:
            # 1. Wait for orchestrator sockets & launch real Python worker hosting `jaspDataDemoNeo`!
            fe_sock = root / "fe-ctrl.sock"
            wk_sock = root / "wk-ctrl.sock"
            for _ in range(100):
                if fe_sock.exists() and wk_sock.exists():
                    break
                time.sleep(0.05)
            assert fe_sock.exists() and wk_sock.exists(), "Orchestrator failed to bind control sockets"

            worker_thread = threading.Thread(
                target=run_worker,
                args=(wk_ctrl_url,),
                kwargs={
                    "dev": True,
                    "modules": {MODULE.name: MODULE},
                    "idle_timeout_s": 25.0,
                    "use_cache": False,
                    "on_registered": lambda _rid, _ch: registered.set(),
                },
                daemon=True,
            )
            worker_thread.start()
            assert registered.wait(timeout=10.0), "Python worker failed to register"

            # 2. Frontend handshake (include auto-generated IPC frontend auth token if present)
            hello_msg: dict[str, Any] = {
                "v": 1,
                "id": "hello-1",
                "type": "hello",
                "client_id": "demo-e2e",
            }
            if fe_ctrl_url.startswith("ipc://"):
                fe_tok_path = Path(fe_ctrl_url.removeprefix("ipc://") + ".token")
                if fe_tok_path.is_file():
                    hello_msg["token"] = fe_tok_path.read_text(encoding="utf-8").strip()
            with pynng.Req0(dial=fe_ctrl_url, recv_timeout=5000, send_timeout=5000) as req:
                req.send(pack_frame(hello_msg))
                ack, _ = unpack_frame(req.recv())
            assert ack.get("type") == "welcome"
            fe_chan_url = ack["channel_url"]
            session_id = ack["session_id"]

            fe_chan = pynng.Pair1(dial=fe_chan_url, recv_timeout=200, send_timeout=5000)
            fe_chan.recv_max_size = 0
            _recv_until(fe_chan, lambda m: m.get("type") == "modules")
            time.sleep(0.2)

            # 3. 0-input SimulateDataset -> creates live ds-1 (`Simulated Data`, 12 rows, 4 cols)
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-sim",
                        "type": "work",
                        "work_id": "a1",
                        "revision": 1,
                        "dataset_ids": [],
                        "kind": "analysis_ng",
                        "payload": {
                            "module": "jaspDataDemoNeo",
                            "module_version": "0.1.0",
                            "analysis": "SimulateDataset",
                            "options": {"nRows": 12, "seed": 42, "datasetTitle": "Simulated Data"},
                        },
                    }
                )
            )
            sim_created, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "dataset_created" and m.get("title") == "Simulated Data",
            )
            ds_sim = sim_created["dataset_id"]
            assert sim_created["rows"] == 12
            assert len(sim_created["schema"]) == 4

            sim_res, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "a1"
                and m.get("status") in ("complete", "fatalError", "validationError"),
            )
            assert sim_res["status"] == "complete"
            assert sim_res["payload"]["committed_outputs"]["datasets"][0]["dataset_id"] == ds_sim

            # 4. 1-input LinearResiduals on ds_sim -> attaches Residuals + Fitted + Fit Summary dataset!
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-ols-1",
                        "type": "work",
                        "work_id": "a2",
                        "revision": 1,
                        "dataset_ids": [ds_sim],
                        "kind": "analysis_ng",
                        "payload": {
                            "module": "jaspDataDemoNeo",
                            "module_version": "0.1.0",
                            "analysis": "LinearResiduals",
                            "options": {
                                "dependent": {"value": "y", "types": "scale"},
                                "predictor": {"value": "x", "types": "scale"},
                                "saveResiduals": True,
                                "saveFitted": True,
                                "createSummaryDataset": True,
                            },
                        },
                    }
                )
            )
            ols_res, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "a2"
                and m.get("revision") == 1
                and m.get("status") in ("complete", "fatalError", "validationError"),
            )
            assert ols_res["status"] == "complete", f"OLS failed: {ols_res}"
            committed_ols = ols_res["payload"]["committed_outputs"]
            assert {c["display_name"] for c in committed_ols["columns"]} == {"Residuals", "Fitted"}
            assert len(committed_ols["datasets"]) == 1

            # 5. Open a second lookup CSV (`ds_lookup`) for a 2-input named-slot JoinDatasets!
            lookup_csv = root / "lookup.csv"
            lookup_csv.write_text("cond,bonus\nControl,10.5\nTreatment,25.5\n", encoding="utf-8")
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-open-lookup",
                        "type": "work",
                        "work_id": "open-lookup",
                        "revision": 0,
                        "dataset_ids": [],
                        "kind": "data",
                        "payload": {
                            "op": "data_open",
                            "source": str(lookup_csv),
                            "format": "csv",
                        },
                    }
                )
            )
            open_res, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "open-lookup"
                and m.get("status") in ("complete", "fatalError"),
            )
            assert open_res["status"] == "complete"
            ds_lookup = open_res["payload"]["dataset_id"]

            # 6. 2-input named-slot JoinDatasets (`left` = ds_sim, `right` = ds_lookup)!
            #    JoinDatasets declares commit="manual", so both outputs arrive as pending previews first!
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-join",
                        "type": "work",
                        "work_id": "a3",
                        "revision": 1,
                        "dataset_ids": [ds_sim, ds_lookup],
                        "dataset_slots": {"left": ds_sim, "right": ds_lookup},
                        "views": [
                            {"dataset_id": ds_sim, "all": True},
                            {"dataset_id": ds_lookup, "all": True},
                        ],
                        "kind": "analysis_ng",
                        "payload": {
                            "module": "jaspDataDemoNeo",
                            "module_version": "0.1.0",
                            "analysis": "JoinDatasets",
                            "options": {
                                "leftKey": {"value": "group", "types": "nominal"},
                                "rightKey": {"value": "cond", "types": "nominal"},
                                "how": "left",
                                "outputTitle": "Enriched Sim",
                                "attachMatchFlag": True,
                            },
                            "dataOutputPolicy": "module",
                        },
                    }
                )
            )
            join_res, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "a3"
                and m.get("status") in ("complete", "fatalError", "validationError"),
            )
            assert join_res["status"] == "complete", f"Join failed: {join_res}"
            committed_join = join_res["payload"]["committed_outputs"]
            assert committed_join["datasets"][0]["pending"] is True
            assert committed_join["datasets"][0]["dataset_id"] == ""
            assert committed_join["columns"][0]["pending"] is True
            assert committed_join["columns"][0]["display_name"] == "Has Match"

            # 6b. Click "Add (Linked)" on `joined` dataset -> creates linked ds_joined!
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-commit-joined",
                        "type": "work",
                        "work_id": "commit-joined",
                        "revision": 0,
                        "dataset_ids": [],
                        "kind": "data",
                        "payload": {
                            "op": "data_commit_output",
                            "commit_output": {
                                "owner_work_id": "a3",
                                "output_key": "joined",
                                "as_copy": False,
                            },
                        },
                    }
                )
            )
            join_created, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "dataset_created" and m.get("title") == "Enriched Sim",
            )
            ds_joined = join_created["dataset_id"]
            assert join_created["rows"] == 12
            assert join_created["analysis_output"]["work_id"] == "a3"
            joined_names = [c["display_name"] for c in join_created["schema"]]
            assert {"id", "group", "x", "y", "Residuals", "Fitted", "bonus"} <= set(joined_names)

            commit_ds_res, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "commit-joined"
                and m.get("status") in ("complete", "fatalError"),
            )
            assert commit_ds_res["status"] == "complete"
            ds_delta = commit_ds_res["payload"]["committed_outputs"]["datasets"][0]
            assert ds_delta["dataset_id"] == ds_joined
            assert ds_delta.get("pending", False) is False
            assert ds_delta.get("detached", False) is False

            # 6c. Click "Add as Copy" on `left_matched` column -> plain editable user column on `ds_sim`!
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-commit-match",
                        "type": "work",
                        "work_id": "commit-match",
                        "revision": 0,
                        "dataset_ids": [],
                        "kind": "data",
                        "payload": {
                            "op": "data_commit_output",
                            "commit_output": {
                                "owner_work_id": "a3",
                                "output_key": "left_matched",
                                "as_copy": True,
                            },
                        },
                    }
                )
            )
            commit_col_res, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "commit-match"
                and m.get("status") in ("complete", "fatalError"),
            )
            assert commit_col_res["status"] == "complete"
            col_delta = commit_col_res["payload"]["committed_outputs"]["columns"][0]
            assert col_delta["dataset_id"] == ds_sim
            assert col_delta["display_name"] == "Has Match"
            assert col_delta["detached"] is True

            # Verify actual joined cell values via `data_view` on `ds_joined`!
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-view-joined",
                        "type": "work",
                        "work_id": "view-joined",
                        "revision": 0,
                        "dataset_ids": [ds_joined],
                        "kind": "data",
                        "payload": {
                            "op": "data_view",
                            "row_offset": 0,
                            "row_limit": 4,
                        },
                    }
                )
            )
            view_res, view_tail = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "view-joined"
                and m.get("status") in ("complete", "fatalError"),
            )
            assert view_res["status"] == "complete"
            rows_tsv = view_tail.decode("utf-8").splitlines()
            assert len(rows_tsv) == 4
            bonus_idx = joined_names.index("bonus")
            assert rows_tsv[0].split("\t")[bonus_idx] == "10.5"
            assert rows_tsv[1].split("\t")[bonus_idx] == "25.5"

            # 7. Close `a3` -> removes `ds_joined` AND removes `Has Match` from `ds_sim`!
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-close-a3",
                        "type": "work_close",
                        "work_id": "a3",
                    }
                )
            )
            removed_ev, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "dataset_removed" and m.get("dataset_id") == ds_joined,
            )
            assert removed_ev["cause"]["work_id"] == "a3"

            # 8. Live E2E CustomPlotsDemo + `plot_render` resize/300dpi/param re-render!
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-custom-plots",
                        "type": "work",
                        "work_id": "a4",
                        "revision": 1,
                        "dataset_ids": [],
                        "kind": "analysis_ng",
                        "payload": {
                            "module": "jaspDataDemoNeo",
                            "module_version": "0.1.0",
                            "analysis": "CustomPlotsDemo",
                            "options": {"nPoints": 150, "correlation": 0.6, "seed": 11},
                        },
                    }
                )
            )
            cp_res, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "a4"
                and m.get("status") in ("complete", "fatalError", "validationError"),
            )
            assert cp_res["status"] == "complete", f"CustomPlotsDemo failed: {cp_res}"
            cp_results_dir = Path(cp_res["payload"]["results_dir"])
            cp_nodes = {n["id"]: n for n in cp_res["payload"]["results"]["nodes"]}
            heat_node = cp_nodes["density_heatmap"]
            assert heat_node["format"] == "png"
            assert (cp_results_dir / heat_node["asset"]).is_file()

            # Re-render the PNG recipe via orchestrator `plot_render` at 600x420 @ 300 DPI + plasma palette!
            fe_chan.send(
                pack_frame(
                    {
                        "v": 1,
                        "id": "w-pr-heat",
                        "type": "work",
                        "work_id": "plot-render-heat-1",
                        "revision": 0,
                        "dataset_ids": [],
                        "kind": "plot_render",
                        "payload": {
                            "module": "jaspDataDemoNeo",
                            "module_version": "0.1.0",
                            "owner_work_id": "a4",
                            "owner_revision": 1,
                            "node_id": "density_heatmap",
                            "recipe": heat_node["recipe"]["name"],
                            "recipe_key": heat_node["recipe"]["key"],
                            "args_ref": heat_node["recipe"]["argsRef"],
                            "data_refs": heat_node["recipe"]["dataRefs"],
                            "format": "png",
                            "width": 600,
                            "height": 420,
                            "dpi": 300,
                            "theme": {"mode": "dark"},
                            "params": {"palette": "plasma", "bandwidth": 0.35, "show_points": False},
                        },
                    }
                )
            )
            pr_res, _ = _recv_until(
                fe_chan,
                lambda m: m.get("type") == "result"
                and m.get("work_id") == "plot-render-heat-1"
                and m.get("status") in ("complete", "fatalError"),
            )
            assert pr_res["status"] == "complete", f"plot_render failed: {pr_res}"
            rendered_rel = pr_res["payload"]["asset"]
            assert rendered_rel.startswith("renders/")
            rendered_file = Path(pr_res["payload"]["results_dir"]) / rendered_rel
            assert rendered_file.is_file()
            assert rendered_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        finally:
            if fe_chan is not None:
                fe_chan.close()
            orch_proc.terminate()
            try:
                orch_proc.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                orch_proc.kill()
            if worker_thread is not None:
                worker_thread.join(timeout=2.0)
