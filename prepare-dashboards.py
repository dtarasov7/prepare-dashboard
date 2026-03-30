#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

__version__ = "v1.0.0"
__author__ = "Tarasov Dmitry"

def load_json(path: Path) -> Dict[str, Any]:
    """
    Load a JSON file into a dictionary using UTF-8 with optional BOM.

    Args:
        path (Path): Path to the source JSON file.

    Returns:
        Dict[str, Any]: Parsed JSON object.

    Raises:
        OSError: If the file cannot be read.
        json.JSONDecodeError: If the file content is not valid JSON.
    """
    with path.open("r", encoding="utf-8-sig") as f:
        return json.load(f)


def save_json(path: Path, data: Dict[str, Any]) -> None:
    """
    Save a dictionary as pretty-printed JSON, creating parent directories if needed.

    Args:
        path (Path): Destination JSON file path.
        data (Dict[str, Any]): JSON-serializable object to write.

    Returns:
        None

    Raises:
        OSError: If the file cannot be written.
        TypeError: If data contains non-serializable objects.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def collect_json_files(root: Path) -> List[Path]:
    """
    Recursively collect and sort all JSON files under a root directory.

    Args:
        root (Path): Input directory root to scan.

    Returns:
        List[Path]: Sorted list of JSON file paths.

    Raises:
        OSError: If directory traversal fails.
    """
    return sorted([p for p in root.rglob("*.json") if p.is_file()])


def deep_copy(obj: Any) -> Any:
    """
    Create a JSON-based deep copy of an object.

    Args:
        obj (Any): JSON-serializable Python object.

    Returns:
        Any: Deep-copied object with no shared mutable references.

    Raises:
        TypeError: If obj contains non-serializable values.
        ValueError: If JSON serialization/deserialization fails.
    """
    return json.loads(json.dumps(obj))


def get_dashboard_object(data: Dict[str, Any]) -> Tuple[Dict[str, Any], bool]:
    """
    Resolve the dashboard payload for both wrapped and plain dashboard formats.

    Args:
        data (Dict[str, Any]): Raw JSON object loaded from a file.

    Returns:
        Tuple[Dict[str, Any], bool]: Dashboard object and wrapped flag.
            wrapped=True means input used {"dashboard": {...}, ...} format.

    Raises:
        None
    """
    # Preserve compatibility with Grafana export wrappers and raw dashboard JSON.
    if isinstance(data, dict) and isinstance(data.get("dashboard"), dict):
        return data["dashboard"], True
    return data, False


def ensure_datasource_variable(
    dashboard: Dict[str, Any],
    ds_type: str = "prometheus",
    var_name: str = "datasource",
) -> bool:
    """
    Ensure the datasource variable exists and is normalized in templating.list.

    Args:
        dashboard (Dict[str, Any]): Dashboard object to mutate in place.
        ds_type (str): Datasource plugin type to enforce.
        var_name (str): Variable name to create or update.

    Returns:
        bool: True if the dashboard was modified, else False.

    Raises:
        None
    """
    modified = False

    if "templating" not in dashboard or not isinstance(dashboard.get("templating"), dict):
        dashboard["templating"] = {"list": []}
        modified = True

    if "list" not in dashboard["templating"] or not isinstance(dashboard["templating"].get("list"), list):
        dashboard["templating"]["list"] = []
        modified = True

    templ_list = dashboard["templating"]["list"]
    existing_idx = None
    existing_var = None

    for i, v in enumerate(templ_list):
        if isinstance(v, dict) and v.get("name") == var_name:
            existing_idx = i
            existing_var = v
            break

    if existing_var is None:
        existing_var = {
            "current": {"text": ds_type},
            "hide": 0,
            "includeAll": False,
            "label": "Datasource",
            "multi": False,
            "name": var_name,
            "options": [],
            "query": ds_type,
            "queryValue": "",
            "refresh": 1,
            "regex": "",
            "skipUrlSync": False,
            "type": "datasource",
        }
        templ_list.insert(0, existing_var)
        modified = True
    else:
        # Keep user-defined fields, but enforce the minimum shape needed for portability.
        if not isinstance(existing_var.get("current"), dict):
            existing_var["current"] = {"text": ds_type}
            modified = True
        elif existing_var["current"].get("text") != ds_type:
            existing_var["current"]["text"] = ds_type
            modified = True

        if existing_var.get("type") != "datasource":
            existing_var["type"] = "datasource"
            modified = True
        if existing_var.get("query") != ds_type:
            existing_var["query"] = ds_type
            modified = True
        if existing_var.get("label") != "Datasource":
            existing_var["label"] = "Datasource"
            modified = True

        if existing_idx != 0:
            # Grafana variable order matters in UI, so keep datasource first.
            templ_list.pop(existing_idx)
            templ_list.insert(0, existing_var)
            modified = True

    return modified


def ensure_interval_variable(
    dashboard: Dict[str, Any],
    ds_type: str = "prometheus",
    datasource_var_name: str = "datasource",
    interval_var_name: str = "interval",
) -> bool:
    """
    Ensure the default interval custom variable exists in templating.list.

    Args:
        dashboard (Dict[str, Any]): Dashboard object to mutate in place.
        ds_type (str): Datasource plugin type used for the interval datasource binding.
        datasource_var_name (str): Name of the datasource variable (usually "datasource").
        interval_var_name (str): Name of the interval variable to ensure.

    Returns:
        bool: True if templating structure or interval variable was added, else False.

    Raises:
        None
    """
    modified = False

    if "templating" not in dashboard or not isinstance(dashboard.get("templating"), dict):
        dashboard["templating"] = {"list": []}
        modified = True

    if "list" not in dashboard["templating"] or not isinstance(dashboard["templating"].get("list"), list):
        dashboard["templating"]["list"] = []
        modified = True

    templ_list = dashboard["templating"]["list"]
    for item in templ_list:
        if isinstance(item, dict) and item.get("name") == interval_var_name:
            # If interval already exists, keep it untouched to avoid clobbering custom values.
            return modified

    interval_variable = {
        "current": {
            "selected": False,
            "text": "1m",
            "value": "1m",
        },
        "datasource": {
            "type": ds_type,
            "uid": f"${datasource_var_name}",
        },
        "hide": 0,
        "includeAll": False,
        "label": "Interval",
        "multi": False,
        "name": interval_var_name,
        "options": [
            {
                "selected": True,
                "text": "1m",
                "value": "1m",
            },
            {
                "selected": False,
                "text": "2m",
                "value": "2m",
            },
            {
                "selected": False,
                "text": "5m",
                "value": "5m",
            },
            {
                "selected": True,
                "text": "15m",
                "value": "15m",
            },
            {
                "selected": False,
                "text": "1h",
                "value": "1h",
            },
            {
                "selected": False,
                "text": "6h",
                "value": "6h",
            },
            {
                "selected": False,
                "text": "1d",
                "value": "1d",
            },
        ],
        "query": "1m, 2m, 5m, 15m, 1h, 6h, 1d",
        "refresh": 0,
        "skipUrlSync": False,
        "type": "custom",
    }

    insert_idx = 1 if templ_list else 0
    templ_list.insert(insert_idx, interval_variable)
    return True


def strip_prometheus_inputs(dashboard: Dict[str, Any], ds_type: str = "prometheus") -> int:
    """
    Remove Prometheus datasource placeholders from dashboard __inputs.

    Args:
        dashboard (Dict[str, Any]): Dashboard object to mutate in place.
        ds_type (str): Datasource plugin type to match for removal.

    Returns:
        int: Number of removed __inputs entries.

    Raises:
        None
    """
    inputs = dashboard.get("__inputs")
    if not isinstance(inputs, list):
        return 0

    removed = 0
    filtered_inputs = []

    for item in inputs:
        is_prometheus_input = (
            isinstance(item, dict)
            and item.get("type") == "datasource"
            and (
                item.get("pluginId") == ds_type
                or item.get("pluginName") == "Prometheus"
                or item.get("name") == "DS_PROMETHEUS"
            )
        )
        if is_prometheus_input:
            removed += 1
            continue
        filtered_inputs.append(item)

    if removed == 0:
        return 0

    # Keep __inputs key present even when it becomes empty for predictable output shape.
    dashboard["__inputs"] = filtered_inputs

    return removed


def ensure_browser_timezone(dashboard: Dict[str, Any]) -> bool:
    """
    Ensure dashboard timezone is set to "browser".

    Args:
        dashboard (Dict[str, Any]): Dashboard object to mutate in place.

    Returns:
        bool: True if timezone was changed, else False.

    Raises:
        None
    """
    if dashboard.get("timezone") == "browser":
        return False

    dashboard["timezone"] = "browser"
    return True


def normalize_templating_prometheus_datasources(
    dashboard: Dict[str, Any],
    ds_type: str = "prometheus",
    datasource_var_name: str = "datasource",
) -> int:
    """
    Normalize templating variable datasource references that target Prometheus.

    Args:
        dashboard (Dict[str, Any]): Dashboard object to mutate in place.
        ds_type (str): Datasource plugin type to normalize to.
        datasource_var_name (str): Variable name used for datasource UID reference.

    Returns:
        int: Number of templating datasource references updated.

    Raises:
        None
    """
    templating = dashboard.get("templating")
    if not isinstance(templating, dict):
        return 0

    templ_list = templating.get("list")
    if not isinstance(templ_list, list):
        return 0

    replacement = {"type": ds_type, "uid": f"${datasource_var_name}"}
    normalized = 0

    for item in templ_list:
        if not isinstance(item, dict):
            continue

        datasource = item.get("datasource")
        # Match both legacy string references and partially structured datasource objects.
        queries_prometheus = isinstance(datasource, str) and datasource in {ds_type, f"${datasource_var_name}"}
        if isinstance(datasource, dict) and (
            datasource.get("type") == ds_type or datasource.get("uid") == f"${datasource_var_name}"
        ):
            queries_prometheus = True

        if not queries_prometheus:
            continue

        if datasource != replacement:
            item["datasource"] = dict(replacement)
            normalized += 1

    return normalized


def rewrite_panel_datasources_recursive(
    node: Any,
    ds_type: str = "prometheus",
    var_name: str = "datasource",
) -> int:
    """
    Recursively normalize datasource fields across a dashboard JSON tree.

    Args:
        node (Any): Current JSON node (dict/list/scalar).
        ds_type (str): Datasource plugin type to normalize to.
        var_name (str): Datasource variable name for UID reference.

    Returns:
        int: Number of datasource fields rewritten.

    Raises:
        None
    """
    replaced = 0
    replacement = {"type": ds_type, "uid": f"${var_name}"}

    if isinstance(node, dict):
        if "datasource" in node:
            ds = node["datasource"]
            should_replace = False

            if isinstance(ds, str):
                should_replace = True
            elif isinstance(ds, dict):
                if ds.get("type") == ds_type:
                    should_replace = True
                elif "type" not in ds and "uid" in ds:
                    # Convert UID-only datasource objects to explicit typed references.
                    should_replace = True

            if should_replace:
                node["datasource"] = dict(replacement)
                replaced += 1

        for k in list(node.keys()):
            replaced += rewrite_panel_datasources_recursive(node[k], ds_type=ds_type, var_name=var_name)

    elif isinstance(node, list):
        for item in node:
            replaced += rewrite_panel_datasources_recursive(item, ds_type=ds_type, var_name=var_name)

    return replaced


def preprocess_dashboard_for_prometheus_variable(
    src_dashboard: Dict[str, Any],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Apply all dashboard normalization steps and collect per-step statistics.

    Args:
        src_dashboard (Dict[str, Any]): Source dashboard object.

    Returns:
        Tuple[Dict[str, Any], Dict[str, Any]]: Processed dashboard and stats map.

    Raises:
        TypeError: If source contains non-serializable values during deep copy.
        ValueError: If deep copy deserialization fails.
    """
    d = deep_copy(src_dashboard)
    stats = {
        "prometheus_inputs_removed": 0,
        "timezone_set_to_browser": False,
        "datasource_variable_added_or_updated": False,
        "interval_variable_added": False,
        "templating_prometheus_datasources_normalized": 0,
        "datasource_rewrites": 0,
    }

    stats["prometheus_inputs_removed"] = strip_prometheus_inputs(d, ds_type="prometheus")
    stats["timezone_set_to_browser"] = ensure_browser_timezone(d)
    stats["datasource_variable_added_or_updated"] = ensure_datasource_variable(
        d, ds_type="prometheus", var_name="datasource"
    )
    stats["interval_variable_added"] = ensure_interval_variable(
        d, ds_type="prometheus", datasource_var_name="datasource", interval_var_name="interval"
    )
    stats["templating_prometheus_datasources_normalized"] = normalize_templating_prometheus_datasources(
        d, ds_type="prometheus", datasource_var_name="datasource"
    )
    stats["datasource_rewrites"] = rewrite_panel_datasources_recursive(
        d, ds_type="prometheus", var_name="datasource"
    )

    return d, stats


def process_dashboard_file(src_path: Path, in_root: Path, out_root: Path) -> Dict[str, Any]:
    """
    Process a single dashboard file and return a structured result record.

    Args:
        src_path (Path): Path to the input JSON file.
        in_root (Path): Root input directory used for relative path mapping.
        out_root (Path): Root output directory where processed files are saved.

    Returns:
        Dict[str, Any]: Processing result with status, stats, and error text if any.

    Raises:
        None: All exceptions are captured and converted into the result["error"] field.
    """
    rel = src_path.relative_to(in_root)
    result = {
        "file": str(rel),
        "ok": False,
        "error": None,
        "prometheus_inputs_removed": 0,
        "timezone_set_to_browser": False,
        "datasource_variable_added_or_updated": False,
        "interval_variable_added": False,
        "templating_prometheus_datasources_normalized": 0,
        "datasource_rewrites": 0,
    }

    try:
        raw = load_json(src_path)
        dashboard, wrapped = get_dashboard_object(raw)
        if not isinstance(dashboard, dict):
            raise ValueError("Dashboard JSON must be an object")

        processed_dashboard, prep_stats = preprocess_dashboard_for_prometheus_variable(dashboard)
        result["prometheus_inputs_removed"] = prep_stats["prometheus_inputs_removed"]
        result["timezone_set_to_browser"] = prep_stats["timezone_set_to_browser"]
        result["datasource_variable_added_or_updated"] = prep_stats["datasource_variable_added_or_updated"]
        result["interval_variable_added"] = prep_stats["interval_variable_added"]
        result["templating_prometheus_datasources_normalized"] = prep_stats[
            "templating_prometheus_datasources_normalized"
        ]
        result["datasource_rewrites"] = prep_stats["datasource_rewrites"]

        if wrapped:
            # Keep wrapper metadata (e.g. "meta") untouched and replace only "dashboard".
            out_data = deep_copy(raw)
            out_data["dashboard"] = processed_dashboard
        else:
            out_data = processed_dashboard

        out_path = out_root / rel
        save_json(out_path, out_data)
        result["ok"] = True
        return result
    except Exception as e:
        result["error"] = f"{e.__class__.__name__}: {e}"
        return result


def main() -> int:
    """
    Parse CLI arguments, process all input dashboards, and emit an optional report.

    Args:
        None

    Returns:
        int: Exit code (0 for success, 1 for partial failures, 2 for missing input directory).

    Raises:
        None directly. argparse may terminate with SystemExit for invalid CLI arguments.
    """
    parser = argparse.ArgumentParser(
        description=f"Prepare Grafana dashboards locally: ensure prometheus datasource variable. {__version__} (c) {__author__}"
    )
    parser.add_argument("--input-dir", required=True, help="Directory with input dashboard JSON files")
    parser.add_argument("--output-dir", required=True, help="Directory for converted JSON files")
    parser.add_argument("--report", default=None, help="Optional path to JSON report")
    args = parser.parse_args()

    in_root = Path(args.input_dir).resolve()
    out_root = Path(args.output_dir).resolve()

    if not in_root.exists():
        print(f"Input dir not found: {in_root}")
        return 2

    files = collect_json_files(in_root)
    if not files:
        print("No JSON files found")
        return 0

    results: List[Dict[str, Any]] = []

    for src in files:
        print(f"\n=== Processing: {src.name} ===")
        res = process_dashboard_file(src, in_root, out_root)
        results.append(res)

        status = "OK" if res["ok"] else "ERR"
        print(f"[{status}] {res['file']}")
        print(
            "      "
            f"prometheus_inputs_removed={res['prometheus_inputs_removed']} "
            f"timezone_set_to_browser={res['timezone_set_to_browser']} "
            f"datasource_var_added_or_updated={res['datasource_variable_added_or_updated']} "
            f"interval_variable_added={res['interval_variable_added']} "
            f"templating_prometheus_datasources_normalized="
            f"{res['templating_prometheus_datasources_normalized']} "
            f"datasource_rewrites={res['datasource_rewrites']}"
        )
        if res["error"]:
            print(f"      error: {res['error']}")

    if args.report:
        rp = Path(args.report).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        with rp.open("w", encoding="utf-8", newline="\n") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"\nReport saved: {rp}")

    total = len(results)
    ok = sum(1 for r in results if r["ok"])
    print(f"\nSummary: {ok}/{total} success")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
