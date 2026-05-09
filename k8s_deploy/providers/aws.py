"""AWS EKS provider — cluster authentication and management."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any, Optional

from k8s_deploy.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class EKSProvider:
    """Amazon Elastic Kubernetes Service provider.

    Handles kubeconfig generation, cluster discovery, and
    IAM-based authentication for EKS clusters.
    """

    region: str = "us-east-1"
    profile: Optional[str] = None
    cluster_name: Optional[str] = None

    def authenticate(self) -> dict[str, Any]:
        """Update kubeconfig for the target EKS cluster.

        Equivalent to:
            aws eks update-kubeconfig --name <cluster> --region <region>
        """
        if not self.cluster_name:
            raise ValueError("cluster_name is required for EKS authentication")

        cmd = [
            "aws", "eks", "update-kubeconfig",
            "--name", self.cluster_name,
            "--region", self.region,
        ]
        if self.profile:
            cmd.extend(["--profile", self.profile])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            logger.info("EKS kubeconfig updated for cluster %s", self.cluster_name)
            return {"status": "authenticated", "cluster": self.cluster_name, "output": result.stdout}
        except FileNotFoundError:
            logger.warning("AWS CLI not found — skipping EKS authentication")
            return {"status": "skipped", "reason": "AWS CLI not installed"}
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"EKS authentication failed: {exc.stderr}") from exc

    def list_clusters(self) -> list[str]:
        """List available EKS clusters in the configured region."""
        cmd = ["aws", "eks", "list-clusters", "--region", self.region, "--output", "json"]
        if self.profile:
            cmd.extend(["--profile", self.profile])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            data = json.loads(result.stdout)
            return data.get("clusters", [])
        except FileNotFoundError:
            logger.warning("AWS CLI not found")
            return []
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Failed to list EKS clusters: {exc.stderr}") from exc

    def get_cluster_info(self) -> dict[str, Any]:
        """Describe the target EKS cluster."""
        if not self.cluster_name:
            raise ValueError("cluster_name is required")

        cmd = [
            "aws", "eks", "describe-cluster",
            "--name", self.cluster_name,
            "--region", self.region,
            "--output", "json",
        ]
        if self.profile:
            cmd.extend(["--profile", self.profile])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            data = json.loads(result.stdout)
            cluster = data.get("cluster", {})
            return {
                "name": cluster.get("name"),
                "status": cluster.get("status"),
                "version": cluster.get("version"),
                "endpoint": cluster.get("endpoint"),
                "platform_version": cluster.get("platformVersion"),
            }
        except FileNotFoundError:
            return {"name": self.cluster_name, "status": "UNKNOWN", "reason": "AWS CLI not installed"}
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Failed to describe cluster: {exc.stderr}") from exc

    def get_nodegroups(self) -> list[str]:
        """List managed node groups for the cluster."""
        if not self.cluster_name:
            raise ValueError("cluster_name is required")

        cmd = [
            "aws", "eks", "list-nodegroups",
            "--cluster-name", self.cluster_name,
            "--region", self.region,
            "--output", "json",
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            data = json.loads(result.stdout)
            return data.get("nodegroups", [])
        except (FileNotFoundError, subprocess.CalledProcessError):
            return []
