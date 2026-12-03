"""Static checks for required Phase 2 deployment configuration."""

from pathlib import Path

import yaml


def test_ci_runs_lint_tests_and_container_build() -> None:
    workflow = yaml.safe_load(Path(".github/workflows/ci-cd.yml").read_text())
    jobs = workflow["jobs"]
    quality_steps = " ".join(str(step) for step in jobs["quality"]["steps"])
    container_steps = " ".join(str(step) for step in jobs["container"]["steps"])
    assert "ruff check" in quality_steps
    assert "pytest -q" in quality_steps
    assert "docker/build-push-action" in container_steps


def test_compose_defines_complete_stack() -> None:
    compose = yaml.safe_load(Path("docker-compose.yml").read_text())
    assert {"api", "frontend", "prometheus", "grafana"} <= set(compose["services"])
    assert compose["services"]["api"]["healthcheck"]


def test_render_blueprint_uses_docker_and_health_check() -> None:
    render = yaml.safe_load(Path("render.yaml").read_text())
    service = render["services"][0]
    assert service["runtime"] == "docker"
    assert service["healthCheckPath"] == "/health"


def test_retraining_workflow_has_remote_triggers_and_dvc() -> None:
    text = Path(".github/workflows/retrain.yml").read_text()
    assert "workflow_dispatch" in text
    assert "repository_dispatch" in text
    assert "dvc repro --force lstm_autoencoder" in text
    assert "dvc push" in text


def test_container_restores_both_serving_models() -> None:
    entrypoint = Path("scripts/container-entrypoint.sh").read_text()
    assert "--target models/lstm_autoencoder" in entrypoint
    assert "--target models/baseline" in entrypoint
    assert "--target data/processed/tabular" in entrypoint


def test_grafana_tracks_anomaly_scores_and_failure_decisions() -> None:
    dashboard = Path("monitoring/grafana/dashboards/machinepulse.json").read_text()
    assert "machinepulse_anomaly_score_bucket" in dashboard
    assert "machinepulse_failure_predictions_total" in dashboard
