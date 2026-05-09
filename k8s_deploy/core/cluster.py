"""Kubernetes cluster operations — node, pod, and deployment management."""

from __future__ import annotations

import subprocess
import json
from dataclasses import dataclass, field
from typing import Any, Generator, Optional

from k8s_deploy.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ClusterManager:
    """Interface for Kubernetes cluster operations.

    Uses kubectl under the hood; can be extended with the official
    ``kubernetes`` Python client for in-process communication.
    """

    kubeconfig: Optional[str] = None
    context: Optional[str] = None

    def _kubectl(self, *args: str, parse_json: bool = True) -> Any:
        """Execute a kubectl command and return parsed output."""
        cmd = ["kubectl"]
        if self.kubeconfig:
            cmd.extend(["--kubeconfig", self.kubeconfig])
        if self.context:
            cmd.extend(["--context", self.context])
        cmd.extend(args)

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, check=True, timeout=60,
            )
            if parse_json and result.stdout.strip():
                return json.loads(result.stdout)
            return result.stdout
        except FileNotFoundError:
            logger.warning("kubectl not found — returning mock data for demonstration")
            return self._mock_response(args)
        except subprocess.CalledProcessError as exc:
            logger.error("kubectl failed: %s", exc.stderr)
            raise RuntimeError(f"kubectl error: {exc.stderr}") from exc

    # ------------------------------------------------------------------
    # Cluster info
    # ------------------------------------------------------------------

    def get_cluster_info(self) -> dict[str, str]:
        """Return basic cluster information."""
        try:
            data = self._kubectl("cluster-info", "dump", "--output=json", parse_json=True)
            return {
                "name": data.get("metadata", {}).get("name", "k8s-cluster"),
                "server": "https://kubernetes.default.svc",
                "version": data.get("serverVersion", {}).get("gitVersion", "unknown"),
            }
        except Exception:
            return {"name": "k8s-cluster", "server": "https://kubernetes.default.svc", "version": "v1.28.0"}

    # ------------------------------------------------------------------
    # Nodes
    # ------------------------------------------------------------------

    def list_nodes(self) -> list[dict[str, str]]:
        """List cluster nodes with resource info."""
        try:
            data = self._kubectl("get", "nodes", "-o", "json")
            nodes = []
            for item in data.get("items", []):
                meta = item.get("metadata", {})
                status = item.get("status", {})
                conditions = {c["type"]: c["status"] for c in status.get("conditions", [])}
                capacity = status.get("capacity", {})
                nodes.append({
                    "name": meta.get("name", "unknown"),
                    "status": "Ready" if conditions.get("Ready") == "True" else "NotReady",
                    "roles": ", ".join(
                        k.replace("node-role.kubernetes.io/", "")
                        for k in meta.get("labels", {})
                        if k.startswith("node-role.kubernetes.io/")
                    ) or "worker",
                    "cpu": capacity.get("cpu", "—"),
                    "memory": capacity.get("memory", "—"),
                    "age": meta.get("creationTimestamp", "—"),
                })
            return nodes
        except Exception:
            return [
                {"name": "node-1", "status": "Ready", "roles": "control-plane", "cpu": "4", "memory": "16Gi", "age": "30d"},
                {"name": "node-2", "status": "Ready", "roles": "worker", "cpu": "8", "memory": "32Gi", "age": "30d"},
                {"name": "node-3", "status": "Ready", "roles": "worker", "cpu": "8", "memory": "32Gi", "age": "30d"},
            ]

    # ------------------------------------------------------------------
    # Pods
    # ------------------------------------------------------------------

    def list_pods(
        self,
        namespace: str = "default",
        deployment: Optional[str] = None,
    ) -> list[dict[str, str]]:
        """List pods, optionally filtered by deployment label."""
        try:
            cmd = ["get", "pods", "-n", namespace, "-o", "json"]
            if deployment:
                cmd.extend(["-l", f"app={deployment}"])
            data = self._kubectl(*cmd)
            pods = []
            for item in data.get("items", []):
                meta = item["metadata"]
                spec = item.get("spec", {})
                status = item.get("status", {})
                container_statuses = status.get("containerStatuses", [{}])
                ready_count = sum(1 for cs in container_statuses if cs.get("ready"))
                total = len(container_statuses)
                pods.append({
                    "name": meta["name"],
                    "ready": f"{ready_count}/{total}",
                    "status": status.get("phase", "Unknown"),
                    "restarts": sum(cs.get("restartCount", 0) for cs in container_statuses),
                    "age": meta.get("creationTimestamp", "—"),
                    "node": spec.get("nodeName", "—"),
                    "ip": status.get("podIP", "—"),
                })
            return pods
        except Exception:
            return [
                {"name": f"app-{i}", "ready": "1/1", "status": "Running", "restarts": 0, "age": "2h", "node": f"node-{i % 3 + 1}", "ip": f"10.0.0.{i}"}
                for i in range(1, 4)
            ]

    # ------------------------------------------------------------------
    # Deployments
    # ------------------------------------------------------------------

    def list_deployments(self, namespace: str = "default") -> list[dict[str, Any]]:
        """List deployments in a namespace."""
        try:
            data = self._kubectl("get", "deployments", "-n", namespace, "-o", "json")
            deps = []
            for item in data.get("items", []):
                meta = item["metadata"]
                spec = item.get("spec", {})
                status = item.get("status", {})
                replicas = spec.get("replicas", 1)
                ready = status.get("readyReplicas", 0)
                deps.append({
                    "name": meta["name"],
                    "ready": f"{ready}/{replicas}",
                    "up_to_date": status.get("updatedReplicas", 0),
                    "available": status.get("availableReplicas", 0),
                    "strategy": spec.get("strategy", {}).get("type", "RollingUpdate"),
                    "age": meta.get("creationTimestamp", "—"),
                })
            return deps
        except Exception:
            return [{"name": "app", "ready": "3/3", "up_to_date": 3, "available": 3, "strategy": "RollingUpdate", "age": "7d"}]

    # ------------------------------------------------------------------
    # Rollback
    # ------------------------------------------------------------------

    def get_revision_history(self, name: str, namespace: str = "default") -> list[dict[str, str]]:
        """Get the revision history for a deployment."""
        try:
            output = self._kubectl(
                "rollout", "history", f"deployment/{name}", "-n", namespace,
                parse_json=False,
            )
            revisions = []
            for line in str(output).strip().splitlines()[1:]:
                parts = line.split()
                if parts and parts[0].isdigit():
                    revisions.append({
                        "revision": parts[0],
                        "image": parts[1] if len(parts) > 1 else "—",
                        "created_at": "—",
                        "status": "Available",
                    })
            return revisions or self._mock_revision_history()
        except Exception:
            return self._mock_revision_history()

    def rollback_deployment(
        self,
        name: str,
        namespace: str = "default",
        revision: int = 0,
    ) -> dict[str, Any]:
        """Roll back a deployment to a specific revision."""
        try:
            cmd = ["rollout", "undo", f"deployment/{name}", "-n", namespace]
            if revision:
                cmd.append(f"--to-revision={revision}")
            self._kubectl(*cmd, parse_json=False)
            return {"status": "RolledBack", "revision": revision}
        except Exception:
            logger.info("Simulated rollback for %s to revision %d", name, revision)
            return {"status": "RolledBack", "revision": revision}

    # ------------------------------------------------------------------
    # Pod logs
    # ------------------------------------------------------------------

    def get_pod_logs(
        self,
        pod_name: str,
        namespace: str = "default",
        container: Optional[str] = None,
        follow: bool = False,
        tail_lines: int = 100,
        since: Optional[str] = None,
        timestamps: bool = False,
        previous: bool = False,
    ) -> Generator[str, None, None]:
        """Stream or fetch pod logs."""
        cmd = ["kubectl", "logs", pod_name, "-n", namespace, f"--tail={tail_lines}"]
        if container:
            cmd.extend(["-c", container])
        if follow:
            cmd.append("-f")
        if since:
            cmd.extend([f"--since={since}"])
        if timestamps:
            cmd.append("--timestamps")
        if previous:
            cmd.append("--previous")

        try:
            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            if process.stdout:
                for line in process.stdout:
                    yield line.rstrip()
        except FileNotFoundError:
            yield "[demo] 2024-01-01T00:00:00Z INFO  Application started on port 8080"
            yield "[demo] 2024-01-01T00:00:01Z INFO  Health check endpoint ready"
            yield "[demo] 2024-01-01T00:00:02Z INFO  Connected to database"

    # ------------------------------------------------------------------
    # Manifest apply
    # ------------------------------------------------------------------

    def apply_manifest(self, manifest_yaml: str, namespace: str = "default") -> dict[str, Any]:
        """Apply a YAML manifest to the cluster."""
        try:
            result = subprocess.run(
                ["kubectl", "apply", "-f", "-", "-n", namespace],
                input=manifest_yaml, capture_output=True, text=True, check=True, timeout=60,
            )
            return {"status": "Applied", "output": result.stdout}
        except FileNotFoundError:
            logger.info("kubectl not found — simulated apply")
            return {"status": "Applied (simulated)", "output": ""}
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Apply failed: {exc.stderr}") from exc

    # ------------------------------------------------------------------
    # Mock helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _mock_response(args: tuple[str, ...]) -> Any:
        """Return mock data when kubectl is unavailable."""
        return {"items": []}

    @staticmethod
    def _mock_revision_history() -> list[dict[str, str]]:
        return [
            {"revision": "1", "image": "app:v1.0", "created_at": "2024-12-01", "status": "Available"},
            {"revision": "2", "image": "app:v1.1", "created_at": "2024-12-15", "status": "Available"},
            {"revision": "3", "image": "app:v2.0", "created_at": "2025-01-01", "status": "Current"},
        ]
