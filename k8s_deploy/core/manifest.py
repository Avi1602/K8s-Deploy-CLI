"""YAML manifest generator and parser using Jinja2 templates."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import yaml
from jinja2 import Environment, FileSystemLoader

from k8s_deploy.utils.logger import get_logger

logger = get_logger(__name__)

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


class ManifestGenerator:
    """Generate Kubernetes manifests from Jinja2 templates."""

    def __init__(self, templates_dir: Optional[Path] = None) -> None:
        self._templates_dir = templates_dir or TEMPLATES_DIR
        self._env = Environment(
            loader=FileSystemLoader(str(self._templates_dir)),
            keep_trailing_newline=True,
        )

    def generate_deployment(
        self,
        name: str,
        image: str,
        namespace: str = "default",
        replicas: int = 3,
        port: int = 8080,
        labels: Optional[dict[str, str]] = None,
        env_vars: Optional[dict[str, str]] = None,
        resources: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Generate a Deployment manifest dict."""
        labels = labels or {"app": name}
        resources = resources or {
            "requests": {"cpu": "100m", "memory": "128Mi"},
            "limits": {"cpu": "500m", "memory": "512Mi"},
        }

        manifest: dict[str, Any] = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": name,
                "namespace": namespace,
                "labels": labels,
            },
            "spec": {
                "replicas": replicas,
                "selector": {"matchLabels": labels},
                "template": {
                    "metadata": {"labels": labels},
                    "spec": {
                        "containers": [
                            {
                                "name": name,
                                "image": image,
                                "ports": [{"containerPort": port}],
                                "resources": resources,
                                "readinessProbe": {
                                    "httpGet": {"path": "/healthz", "port": port},
                                    "initialDelaySeconds": 5,
                                    "periodSeconds": 10,
                                },
                                "livenessProbe": {
                                    "httpGet": {"path": "/healthz", "port": port},
                                    "initialDelaySeconds": 15,
                                    "periodSeconds": 20,
                                },
                            }
                        ]
                    },
                },
            },
        }

        if env_vars:
            manifest["spec"]["template"]["spec"]["containers"][0]["env"] = [
                {"name": k, "value": v} for k, v in env_vars.items()
            ]

        return manifest

    def generate_service(
        self,
        name: str,
        namespace: str = "default",
        port: int = 80,
        target_port: int = 8080,
        service_type: str = "ClusterIP",
    ) -> dict[str, Any]:
        """Generate a Service manifest dict."""
        return {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {
                "name": name,
                "namespace": namespace,
                "labels": {"app": name},
            },
            "spec": {
                "type": service_type,
                "selector": {"app": name},
                "ports": [
                    {"protocol": "TCP", "port": port, "targetPort": target_port},
                ],
            },
        }

    def generate_ingress(
        self,
        name: str,
        namespace: str = "default",
        host: str = "app.example.com",
        service_port: int = 80,
    ) -> dict[str, Any]:
        """Generate an Ingress manifest dict."""
        return {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "Ingress",
            "metadata": {
                "name": name,
                "namespace": namespace,
                "annotations": {
                    "nginx.ingress.kubernetes.io/rewrite-target": "/",
                },
            },
            "spec": {
                "rules": [
                    {
                        "host": host,
                        "http": {
                            "paths": [
                                {
                                    "path": "/",
                                    "pathType": "Prefix",
                                    "backend": {
                                        "service": {
                                            "name": name,
                                            "port": {"number": service_port},
                                        }
                                    },
                                }
                            ]
                        },
                    }
                ]
            },
        }

    def generate_hpa(
        self,
        name: str,
        namespace: str = "default",
        min_replicas: int = 2,
        max_replicas: int = 10,
        target_cpu: int = 70,
    ) -> dict[str, Any]:
        """Generate a HorizontalPodAutoscaler manifest dict."""
        return {
            "apiVersion": "autoscaling/v2",
            "kind": "HorizontalPodAutoscaler",
            "metadata": {"name": name, "namespace": namespace},
            "spec": {
                "scaleTargetRef": {
                    "apiVersion": "apps/v1",
                    "kind": "Deployment",
                    "name": name,
                },
                "minReplicas": min_replicas,
                "maxReplicas": max_replicas,
                "metrics": [
                    {
                        "type": "Resource",
                        "resource": {
                            "name": "cpu",
                            "target": {"type": "Utilization", "averageUtilization": target_cpu},
                        },
                    }
                ],
            },
        }

    @staticmethod
    def render_yaml(manifest: dict[str, Any]) -> str:
        """Render a manifest dict as YAML string."""
        return yaml.dump(manifest, default_flow_style=False, sort_keys=False)

    @staticmethod
    def parse_yaml(content: str) -> dict[str, Any]:
        """Parse a YAML string into a manifest dict."""
        return yaml.safe_load(content)

    @staticmethod
    def save_manifest(manifest: dict[str, Any], path: str) -> None:
        """Write a manifest dict to a YAML file."""
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            yaml.dump(manifest, default_flow_style=False, sort_keys=False),
            encoding="utf-8",
        )
        logger.info("Manifest written to %s", path)
