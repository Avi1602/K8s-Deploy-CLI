"""Health check engine for deployments and pods."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from k8s_deploy.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class HealthResult:
    """Result of a health check."""

    healthy: bool
    message: str
    checks_passed: int = 0
    checks_total: int = 0
    details: Optional[dict] = None


class HealthChecker:
    """Run health and readiness checks against a Kubernetes deployment."""

    def __init__(self, retries: int = 5, interval: float = 3.0) -> None:
        self.retries = retries
        self.interval = interval

    def check_deployment(
        self,
        name: str,
        namespace: str = "default",
        expected_replicas: int = 3,
        timeout: int = 120,
    ) -> HealthResult:
        """Verify a deployment has reached the desired state.

        Checks:
        1. All replicas are available.
        2. No pods in CrashLoopBackOff or Error state.
        3. Readiness probes pass.
        """
        from k8s_deploy.core.cluster import ClusterManager

        cluster = ClusterManager()
        deadline = time.time() + timeout
        last_error = ""

        for attempt in range(1, self.retries + 1):
            if time.time() > deadline:
                return HealthResult(
                    healthy=False,
                    message=f"Health check timed out after {timeout}s: {last_error}",
                    checks_passed=0,
                    checks_total=3,
                )

            try:
                pods = cluster.list_pods(namespace=namespace, deployment=name)
                running = [p for p in pods if p["status"] == "Running"]
                crashloop = [p for p in pods if p["status"] in ("CrashLoopBackOff", "Error")]

                checks_passed = 0
                total_checks = 3

                # Check 1 — correct replica count
                if len(running) >= expected_replicas:
                    checks_passed += 1
                else:
                    last_error = f"Running pods: {len(running)}/{expected_replicas}"

                # Check 2 — no crash-looping pods
                if not crashloop:
                    checks_passed += 1
                else:
                    last_error = f"{len(crashloop)} pod(s) in CrashLoopBackOff"

                # Check 3 — all pods report ready
                all_ready = all(
                    p.get("ready", "0/0").split("/")[0] == p.get("ready", "0/0").split("/")[1]
                    for p in running
                )
                if all_ready:
                    checks_passed += 1
                else:
                    last_error = "Not all pods are ready"

                if checks_passed == total_checks:
                    return HealthResult(
                        healthy=True,
                        message="All health checks passed",
                        checks_passed=checks_passed,
                        checks_total=total_checks,
                    )

            except Exception as exc:
                last_error = str(exc)

            logger.debug("Health check attempt %d/%d — %s", attempt, self.retries, last_error)
            time.sleep(self.interval)

        return HealthResult(
            healthy=False,
            message=f"Health checks failed after {self.retries} attempts: {last_error}",
            checks_passed=0,
            checks_total=3,
        )

    def check_pod_readiness(self, pod_name: str, namespace: str = "default") -> HealthResult:
        """Check if a specific pod is ready."""
        from k8s_deploy.core.cluster import ClusterManager

        cluster = ClusterManager()
        pods = cluster.list_pods(namespace=namespace)
        target = next((p for p in pods if p["name"] == pod_name), None)

        if target is None:
            return HealthResult(healthy=False, message=f"Pod '{pod_name}' not found")

        if target["status"] != "Running":
            return HealthResult(healthy=False, message=f"Pod status: {target['status']}")

        ready_parts = target.get("ready", "0/0").split("/")
        if ready_parts[0] == ready_parts[1]:
            return HealthResult(healthy=True, message="Pod is ready")

        return HealthResult(healthy=False, message=f"Pod ready: {target.get('ready')}")
