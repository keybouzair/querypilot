from app.logging.query_log import run_metrics


def test_run_metrics_empty_log():
    assert run_metrics([]) == {"runs": 0, "success_rate": 0.0, "avg_latency_ms": 0.0, "avg_retries": 0.0}


def test_run_metrics_aggregates_runs():
    result = run_metrics([
        {"success": True, "latency_ms": 100, "retries": 0},
        {"success": False, "latency_ms": 300, "retries": 2},
    ])
    assert result == {"runs": 2, "success_rate": 50.0, "avg_latency_ms": 200.0, "avg_retries": 1.0}
