"""Deployment strategy implementations — rolling, blue-green, canary."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any

import yaml

from k8s_deploy.core.cluster import ClusterManager
from k8s_deploy.utils.logger import get_logger

logger = get_logger(__name__)


class StrategyType(str, Enum):
    """Supported deployment strategy types."""

    ROLLING = "rolling"
    BLUE_GREEN = "blue-green"
    CANARY = "canary"


class BaseStrategy(ABC):
    """Abstract base for all deployment strategies."""

    @abstractmethod
    def validate(self, manifest: dict[str, Any]) -> bool:
        """Validate the manifest against strategy requirements."""
        ...

    @abstractmethod
    def execute(
        self,
        manifest: dict[str, Any],
        namespace: str = "default",
        timeout: int = 300,
    ) -> dict[str, Any]:
        """Execute the deployment and return a result summary."""
        ...


class RollingUpdateStrategy(BaseStrategy):
    """Standard rolling-update deployment."""

    def __init__(self, max_surge: str = "25%", max_unavailable: str = "0") -> None:
        self.max_surge = max_surge
        self.max_unavailable = max_unavailable

    def validate(self, manifest: dict[str, Any]) -> bool:
        if manifest.get("kind") != "Deployment":
            raise ValueError("Rolling update requires a Deployment manifest")
        return True

    def execute(
        self,
        manifest: dict[str, Any],
        namespace: str = "default",
        timeout: int = 300,
    ) -> dict[str, Any]:
        manifest.setdefault("spec", {})["strategy"] = {
            "type": "RollingUpdate",
            "rollingUpdate": {
                "maxSurge": self.max_surge,
                "maxUnavailable": self.max_unavailable,
            },
        }
        manifest_yaml = yaml.dump(manifest, default_flow_style=False)

        cluster = ClusterManager()
        result = cluster.apply_manifest(manifest_yaml, namespace=namespace)
        logger.info("Rolling update applied: %s", result.get("status"))
        return {"status": "Deployed", "strategy": "rolling", "revision": 1, **result}


class BlueGreenStrategy(BaseStrategy):
    """Blue-green deployment with traffic switch."""

    def validate(self, manifest: dict[str, Any]) -> bool:
        if manifest.get("kind") != "Deployment":
            raise ValueError("Blue-green requires a Deployment manifest")
        return True

    def execute(
        self,
        manifest: dict[str, Any],
        namespace: str = "default",
        timeout: int = 300,
    ) -> dict[str, Any]:
        name = manifest["metadata"]["name"]
        labels = manifest["metadata"].get("labels", {})

        # Create the "green" deployment alongside the existing "blue"
        green_manifest = manifest.copy()
        green_manifest["metadata"] = {
            **manifest["metadata"],
            "name": f"{name}-green",
            "labels": {**labels, "slot": "green"},
        }
        green_manifest["spec"]["template"]["metadata"]["labels"] = {
            **manifest["spec"]["template"]["metadata"].get("labels", {}),
            "slot": "green",
        }

        green_yaml = yaml.dump(green_manifest, default_flow_style=False)
        cluster = ClusterManager()
        result = cluster.apply_manifest(green_yaml, namespace=namespace)

        logger.info(
            "Blue-green: green deployment created. Switch traffic by updating the service selector."
        )

        return {
            "status": "Deployed",
            "strategy": "blue-green",
            "active_slot": "green",
            "revision": 1,
            **result,
        }


class CanaryStrategy(BaseStrategy):
    """Canary deployment with incremental traffic promotion."""

    def __init__(self, canary_weight: int = 10, canary_steps: int = 5) -> None:
        self.canary_weight = canary_weight
        self.canary_steps = canary_steps

    def validate(self, manifest: dict[str, Any]) -> bool:
        if manifest.get("kind") != "Deployment":
            raise ValueError("Canary strategy requires a Deployment manifest")
        return True

    def execute(
        self,
        manifest: dict[str, Any],
        namespace: str = "default",
        timeout: int = 300,
    ) -> dict[str, Any]:
        name = manifest["metadata"]["name"]

        # Create a canary deployment with a single replica
        canary_manifest = manifest.copy()
        canary_manifest["metadata"] = {
            **manifest["metadata"],
            "name": f"{name}-canary",
        }
        canary_manifest["spec"]["replicas"] = 1

        canary_yaml = yaml.dump(canary_manifest, default_flow_style=False)
        cluster = ClusterManager()
        result = cluster.apply_manifest(canary_yaml, namespace=namespace)

        step_weight = (100 - self.canary_weight) / max(self.canary_steps - 1, 1)
        weights = [
            min(round(self.canary_weight + step_weight * i), 100)
            for i in range(self.canary_steps)
        ]
        weights[-1] = 100  # ensure final step is always full promotion

        logger.info("Canary: promotion steps (traffic %%): %s", weights)

        return {
            "status": "Deployed",
            "strategy": "canary",
            "canary_weights": weights,
            "revision": 1,
            **result,
        }


class DeploymentStrategy:
    """Factory for deployment strategies."""

    _registry: dict[StrategyType, type[BaseStrategy]] = {
        StrategyType.ROLLING: RollingUpdateStrategy,
        StrategyType.BLUE_GREEN: BlueGreenStrategy,
        StrategyType.CANARY: CanaryStrategy,
    }

    @classmethod
    def create(
        cls,
        strategy_type: StrategyType,
        **kwargs: Any,
    ) -> BaseStrategy:
        """Instantiate a strategy by type."""
        strategy_cls = cls._registry.get(strategy_type)
        if strategy_cls is None:
            raise ValueError(f"Unknown strategy: {strategy_type}")

        if strategy_type == StrategyType.ROLLING:
            return strategy_cls(
                max_surge=kwargs.get("max_surge", "25%"),
                max_unavailable=kwargs.get("max_unavailable", "0"),
            )
        if strategy_type == StrategyType.CANARY:
            return strategy_cls(
                canary_weight=kwargs.get("canary_weight", 10),
                canary_steps=kwargs.get("canary_steps", 5),
            )
        return strategy_cls()
