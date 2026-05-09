"""Azure AKS provider — cluster authentication and management."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any, Optional

from k8s_deploy.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AKSProvider:
    """Azure Kubernetes Service provider.

    Handles kubeconfig merging, cluster discovery, and
    service-principal / managed-identity authentication.
    """

    subscription_id: Optional[str] = None
    resource_group: Optional[str] = None
    cluster_name: Optional[str] = None

    def authenticate(self) -> dict[str, Any]:
        """Merge AKS credentials into the local kubeconfig.

        Equivalent to:
            az aks get-credentials --resource-group <rg> --name <cluster>
        """
        if not self.resource_group or not self.cluster_name:
            raise ValueError("resource_group and cluster_name are required for AKS authentication")

        cmd = [
            "az", "aks", "get-credentials",
            "--resource-group", self.resource_group,
            "--name", self.cluster_name,
            "--overwrite-existing",
        ]
        if self.subscription_id:
            cmd.extend(["--subscription", self.subscription_id])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            logger.info("AKS credentials merged for cluster %s", self.cluster_name)
            return {"status": "authenticated", "cluster": self.cluster_name, "output": result.stdout}
        except FileNotFoundError:
            logger.warning("Azure CLI not found — skipping AKS authentication")
            return {"status": "skipped", "reason": "Azure CLI not installed"}
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"AKS authentication failed: {exc.stderr}") from exc

    def list_clusters(self) -> list[dict[str, str]]:
        """List AKS clusters in the subscription."""
        cmd = ["az", "aks", "list", "--output", "json"]
        if self.subscription_id:
            cmd.extend(["--subscription", self.subscription_id])
        if self.resource_group:
            cmd.extend(["--resource-group", self.resource_group])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            clusters = json.loads(result.stdout)
            return [
                {
                    "name": c.get("name", ""),
                    "resource_group": c.get("resourceGroup", ""),
                    "location": c.get("location", ""),
                    "kubernetes_version": c.get("kubernetesVersion", ""),
                    "provisioning_state": c.get("provisioningState", ""),
                }
                for c in clusters
            ]
        except FileNotFoundError:
            return []
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Failed to list AKS clusters: {exc.stderr}") from exc

    def get_cluster_info(self) -> dict[str, Any]:
        """Get details for the target AKS cluster."""
        if not self.resource_group or not self.cluster_name:
            raise ValueError("resource_group and cluster_name are required")

        cmd = [
            "az", "aks", "show",
            "--resource-group", self.resource_group,
            "--name", self.cluster_name,
            "--output", "json",
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            data = json.loads(result.stdout)
            return {
                "name": data.get("name"),
                "location": data.get("location"),
                "kubernetes_version": data.get("kubernetesVersion"),
                "provisioning_state": data.get("provisioningState"),
                "fqdn": data.get("fqdn"),
                "node_count": sum(
                    pool.get("count", 0)
                    for pool in data.get("agentPoolProfiles", [])
                ),
            }
        except FileNotFoundError:
            return {"name": self.cluster_name, "status": "UNKNOWN", "reason": "Azure CLI not installed"}
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Failed to describe AKS cluster: {exc.stderr}") from exc

    def scale_nodepool(self, nodepool_name: str, node_count: int) -> dict[str, Any]:
        """Scale an AKS node pool."""
        if not self.resource_group or not self.cluster_name:
            raise ValueError("resource_group and cluster_name are required")

        cmd = [
            "az", "aks", "nodepool", "scale",
            "--resource-group", self.resource_group,
            "--cluster-name", self.cluster_name,
            "--name", nodepool_name,
            "--node-count", str(node_count),
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=120)
            return {"status": "scaled", "nodepool": nodepool_name, "node_count": node_count}
        except (FileNotFoundError, subprocess.CalledProcessError) as exc:
            raise RuntimeError(f"Failed to scale nodepool: {exc}") from exc
