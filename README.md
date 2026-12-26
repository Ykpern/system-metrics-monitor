# System Metrics Monitor

CPU utilization is a ratio over time, so different interval lengths affect aggregate load. The tool explains this difference and a smoothed trend using supplied process-time measurements.

[![Tests](https://github.com/Ykpern/system-metrics-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/system-metrics-monitor/actions/workflows/tests.yml)

## Why a weighted CPU value differs from the mean

CPU deltas of one over two wall units and three over four produce interval utilizations of 50% and 75%. Weighted utilization is 66.67%, and one interval meets the sample saturation condition.

| Measurement | Result | Report field |
| --- | --- | --- |
| Weighted CPU utilization | `66.67` | `weighted_percent` |
| Peak core observation | `75.0` | `peak` |
| Threshold exceedance count | `1` | `engineering_analysis.saturated_intervals` |

`intervals` contains `cpu_delta` and positive `wall_delta`; `threshold` is the sample utilization percentage.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `threshold`: integer; `intervals`: array (2 items; object).

## Smooth the trend without hiding raw peaks

The core model divides CPU-time delta by wall-time delta, reports individual intervals and a weighted total. An independent trend estimator calculates an exponential moving average using a fixed coefficient and counts threshold saturation intervals.

Calculate the total ratio from accumulated times rather than averaging percentages. An exponential moving average gives historical observations less weight; preserve raw saturation counts alongside it.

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

## Interpretation limits

These are synthetic process-time readings; the demo is not a system-wide observability agent, and multicore usage interpretation requires care.

## Repeat the experiment

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/system-metrics-monitor.git
cd system-metrics-monitor
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Implementation entry points

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`process_metrics.py`](process_metrics.py) | Calculate utilization metrics | `utilization`, `sample` |
| [`metrics_report.py`](metrics_report.py) | Load trend report (scenario orchestration) | `base_run`, `run` |
| [`utilization_trends.py`](utilization_trends.py) | Smooth and classify saturation | `analyze` |

## Follow-up experiment

Change an interval's duration while holding its percentage constant to see the weighted aggregate move.

<details>
<summary>Run multiple inputs — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>

## Reproduce the checks

[`test_utilization_trends.py`](test_utilization_trends.py) checks the sample invariants, including:

```python
self.assertAlmostEqual(report['weighted_utilization'], 66.667, places=3)
self.assertEqual(report['saturated_intervals'], 1)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_process_metrics.py
python test_metrics_report.py
python test_server.py
python test_utilization_trends.py
python test_client.py
python test_batch_runner.py
```
