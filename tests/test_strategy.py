"""Tests for deployment strategies."""

from __future__ import annotations

import pytest

from k8s_deploy.core.strategy import (
    BlueGreenStrategy,
    CanaryStrategy,
    DeploymentStrategy,
    RollingUpdateStrategy,
    StrategyType,
)


def _sample_manifest(name: str = "test-app") -> dict:
    """Create a minimal Deployment manifest for testing."""
    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {"name": name, "namespace": "default", "labels": {"app": name}},
        "spec": {
            "replicas": 3,
            "selector": {"matchLabels": {"app": name}},
            "template": {
                "metadata": {"labels": {"app": name}},
                "spec": {
                    "containers": [
                        {"name": name, "image": f"{name}:latest", "ports": [{"containerPort": 8080}]}
                    ]
                },
            },
        },
    }


class TestRollingUpdateStrategy:
    """Tests for the RollingUpdateStrategy."""

    def test_validate_deployment(self) -> None:
        strategy = RollingUpdateStrategy()
        assert strategy.validate(_sample_manifest()) is True

    def test_validate_rejects_non_deployment(self) -> None:
        strategy = RollingUpdateStrategy()
        with pytest.raises(ValueError, match="Deployment"):
            strategy.validate({"kind": "Service"})

    def test_execute_adds_strategy(self) -> None:
        strategy = RollingUpdateStrategy(max_surge="50%", max_unavailable="1")
        manifest = _sample_manifest()
        result = strategy.execute(manifest, namespace="test")
        assert result["strategy"] == "rolling"
        assert manifest["spec"]["strategy"]["type"] == "RollingUpdate"
        assert manifest["spec"]["strategy"]["rollingUpdate"]["maxSurge"] == "50%"


class TestBlueGreenStrategy:
    """Tests for the BlueGreenStrategy."""

    def test_validate_deployment(self) -> None:
        strategy = BlueGreenStrategy()
        assert strategy.validate(_sample_manifest()) is True

    def test_execute_returns_green_slot(self) -> None:
        strategy = BlueGreenStrategy()
        result = strategy.execute(_sample_manifest(), namespace="prod")
        assert result["strategy"] == "blue-green"
        assert result["active_slot"] == "green"


class TestCanaryStrategy:
    """Tests for the CanaryStrategy."""

    def test_validate_deployment(self) -> None:
        strategy = CanaryStrategy()
        assert strategy.validate(_sample_manifest()) is True

    def test_execute_returns_canary_weights(self) -> None:
        strategy = CanaryStrategy(canary_weight=10, canary_steps=5)
        result = strategy.execute(_sample_manifest(), namespace="staging")
        assert result["strategy"] == "canary"
        assert isinstance(result["canary_weights"], list)
        assert result["canary_weights"][0] == 10
        assert result["canary_weights"][-1] == 100


class TestDeploymentStrategyFactory:
    """Tests for the factory method."""

    def test_create_rolling(self) -> None:
        s = DeploymentStrategy.create(StrategyType.ROLLING, max_surge="30%")
        assert isinstance(s, RollingUpdateStrategy)

    def test_create_blue_green(self) -> None:
        s = DeploymentStrategy.create(StrategyType.BLUE_GREEN)
        assert isinstance(s, BlueGreenStrategy)

    def test_create_canary(self) -> None:
        s = DeploymentStrategy.create(StrategyType.CANARY, canary_weight=20, canary_steps=4)
        assert isinstance(s, CanaryStrategy)

    def test_create_unknown_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown strategy"):
            DeploymentStrategy.create("invalid")  # type: ignore[arg-type]
