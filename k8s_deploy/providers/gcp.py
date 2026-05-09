"""GCP GKE provider — cluster authentication and management."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any, Optional

from k8s_deploy.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class GKEProvider:
    """Google Kubernetes Engine provider.

    Handles kubeconfig generation, cluster discovery, and
    service-account / workload-identity authentication.
    """

    project_id: Optional[str] = None
    zone: str = "us-central1-a"
    cluster_name: Optional[str] = None

    def authenticate(self) -> dict[str, Any]:
        """Fetch GKE credentials into the local kubeconfig.

        Equivalent to:
            gcloud container clusters get-credentials <cluster> --zone <zone>
        """
        if not self.cluster_name:
            raise ValueError("cluster_name is required for GKE authentication")

        cmd = [
            "gcloud", "container", "clusters", "get-credentials",
            self.cluster_name,
            "--zone", self.zone,
        ]
        if self.project_id:
            cmd.extend(["--project", self.project_id])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            logger.info("GKE credentials fetched for cluster %s", self.cluster_name)
            return {"status": "authenticated", "cluster": self.cluster_name, "output": result.stdout}
        except FileNotFoundError:
            logger.warning("gcloud CLI not found — skipping GKE authentication")
            return {"status": "skipped", "reason": "gcloud CLI not installed"}
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"GKE authentication failed: {exc.stderr}") from exc

    def list_clusters(self) -> list[dict[str, str]]:
        """List GKE clusters in the project."""
        cmd = ["gcloud", "container", "clusters", "list", "--format=json"]
        if self.project_id:
            cmd.extend(["--project", self.project_id])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            clusters = json.loads(result.stdout)
            return [
                {
                    "name": c.get("name", ""),
                    "location": c.get("location", ""),
                    "status": c.get("status", ""),
                    "node_count": str(c.get("currentNodeCount", 0)),
                    "master_version": c.get("currentMasterVersion", ""),
                }
                for c in clusters
            ]
        except FileNotFoundError:
            return []
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Failed to list GKE clusters: {exc.stderr}") from exc

    def get_cluster_info(self) -> dict[str, Any]:
        """Get details for the target GKE cluster."""
        if not self.cluster_name:
            raise ValueError("cluster_name is required")

        cmd = [
            "gcloud", "container", "clusters", "describe",
            self.cluster_name,
            "--zone", self.zone,
            "--format=json",
        ]
        if self.project_id:
            cmd.extend(["--project", self.project_id])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            data = json.loads(result.stdout)
            return {
                "name": data.get("name"),
                "location": data.get("location"),
                "status": data.get("status"),
                "master_version": data.get("currentMasterVersion"),
                "node_version": data.get("currentNodeVersion"),
                "endpoint": data.get("endpoint"),
                "node_count": data.get("currentNodeCount"),
            }
        except FileNotFoundError:
            return {"name": self.cluster_name, "status": "UNKNOWN", "reason": "gcloud CLI not installed"}
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Failed to describe GKE cluster: {exc.stderr}") from exc

    def resize_cluster(self, node_count: int, node_pool: str = "default-pool") -> dict[str, Any]:
        """Resize a GKE node pool."""
        if not self.cluster_name:
            raise ValueError("cluster_name is required")

        cmd = [
            "gcloud", "container", "clusters", "resize",
            self.cluster_name,
            "--zone", self.zone,
            "--node-pool", node_pool,
            "--num-nodes", str(node_count),
            "--quiet",
        ]
        if self.project_id:
            cmd.extend(["--project", self.project_id])

        try:
            subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=120)
            return {"status": "resized", "node_pool": node_pool, "node_count": node_count}
        except (FileNotFoundError, subprocess.CalledProcessError) as exc:
            raise RuntimeError(f"Failed to resize cluster: {exc}") from exc
