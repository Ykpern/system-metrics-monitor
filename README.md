# System Metrics Monitor

[![Tests](https://github.com/Ykpern/system-metrics-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/system-metrics-monitor/actions/workflows/tests.yml)

CPU utilization is a ratio over time, so different interval lengths affect aggregate load. The tool explains this difference and a smoothed trend using supplied process-time measurements.

## How it works

The core model divides CPU-time delta by wall-time delta, reports individual intervals and a weighted total. An independent trend estimator calculates an exponential moving average using a fixed coefficient and counts threshold saturation intervals.

### Weighted CPU utilization and smoothing

The trend estimator integrates CPU and wall deltas while independently calculating exponentially smoothed interval utilization.

```mermaid
flowchart TD
    START["Initialize CPU and wall totals"] --> A
    A["CPU and wall-time interval"] --> B{"Wall positive and CPU nonnegative?"}
    B -->|No| X["Reject invalid interval"]
    B -->|Yes| C["Calculate interval utilization"]
    C --> D["Accumulate CPU and wall deltas"]
    C --> E{"First sample?"}
    E -->|Yes| F["Initialize moving average"]
    E -->|No| G["Blend 40 percent current with previous average"]
    F --> H["Check saturation threshold"]
    G --> H
    H --> I["Append trend record"]
    D --> J{"More intervals?"}
    I --> J
    J -->|Yes| A
    J -->|No| K["Compute weighted utilization from cumulative deltas"]
    K --> L["Trend and saturation totals"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/system-metrics-monitor.git
cd system-metrics-monitor
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`intervals` contains `cpu_delta` and positive `wall_delta`; `threshold` is the sample utilization percentage.

| Field | Shape in the fixture |
| --- | --- |
| `threshold` | integer |
| `intervals` | array (2 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "threshold": 70,
  "intervals": [
    {
      "id": "a",
      "cpu_delta": 1,
      "wall_delta": 2
    },
    {
      "id": "b",
      "cpu_delta": 3,
      "wall_delta": 4
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `weighted_percent` | Weighted CPU utilization | `66.67` |
| `peak` | Peak core observation | `75.0` |
| `engineering_analysis.saturated_intervals` | Threshold exceedance count | `1` |

The `engineering_analysis` section comes from `utilization_trends.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Change an interval's duration while holding its percentage constant to see the weighted aggregate move.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`process_metrics.py`](process_metrics.py) | Calculate utilization metrics. |
| [`metrics_report.py`](metrics_report.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`utilization_trends.py`](utilization_trends.py) | Smooth and classify saturation. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `utilization_trends.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_utilization_trends.py`](test_utilization_trends.py) pins the following sample expectations (excerpt):

```python
self.assertAlmostEqual(report['weighted_utilization'], 66.667, places=3)
self.assertEqual(report['saturated_intervals'], 1)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_process_metrics.py
python test_metrics_report.py
python test_server.py
python test_utilization_trends.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

These are synthetic process-time readings; the demo is not a system-wide observability agent, and multicore usage interpretation requires care.
