# prepare-dashboards

[![Version](https://img.shields.io/badge/version-1.0.0-2ea44f)](CHANGELOG.md)

The `prepare-dashboards.py` script performs local JSON dashboard transformations only.

## What the script does

For each JSON file:

1. Detects the dashboard object:
   - if the file is in `{"dashboard": {...}, "meta": {...}}` format, only `dashboard` is modified;
   - otherwise, the root object is modified.
2. Removes Prometheus datasource entries from `__inputs` (`pluginId=prometheus`, `pluginName=Prometheus`, `name=DS_PROMETHEUS`) so import does not require manual datasource selection.
3. Sets `timezone = "browser"`.
4. Adds or updates the `datasource` variable in `templating.list`:
   - `type = "datasource"`
   - `query = "prometheus"`
   - `current.text = "prometheus"`
   - `label = "Datasource"`
   - the variable is moved to the first position.
5. Adds the `interval` variable (if missing) to `templating.list` right after `datasource`:
   - `type = "custom"`
   - `name = "interval"`
   - default values: `1m, 2m, 5m, 15m, 1h, 6h, 1d`
   - `datasource` is bound to `"$datasource"`.
6. Normalizes `templating.list[*].datasource` for variables that reference Prometheus to:

```json
{
  "type": "prometheus",
  "uid": "$datasource"
}
```

7. Recursively rewrites `datasource` across the whole JSON (panels, targets, etc.) to the same format.
8. Saves output to `output-dir`, preserving subfolder structure.

## Run

```bash
python prepare-dashboards.py \
  --input-dir ./dashboards \
  --output-dir ./dashboards-prepared \
  --report ./report.json
```

`--report` is optional.
All `*.json` files are processed recursively inside `--input-dir`.

## What is included in the report

If `--report` is provided, the report stores per-file fields:

- `ok`, `error`
- `prometheus_inputs_removed`
- `timezone_set_to_browser`
- `datasource_variable_added_or_updated`
- `interval_variable_added`
- `templating_prometheus_datasources_normalized`
- `datasource_rewrites`

## Important

- All changes are local JSON file transformations only.

## Author

**Tarasov Dmitry**
- Email: dtarasov7@gmail.com

## Attribution
Parts of this code were generated with assistance
