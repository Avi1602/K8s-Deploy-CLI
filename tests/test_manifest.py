"""Tests for manifest generation."""

from __future__ import annotations

import yaml

from k8s_deploy.core.manifest import ManifestGenerator


class TestManifestGenerator:
    """Tests for the ManifestGenerator class."""

    def setup_method(self) -> None:
        self.generator = ManifestGenerator()

    def test_generate_deployment(self) -> None:
        """Generate a basic deployment manifest."""
        manifest = self.generator.generate_deployment(
            name="test-app", image="nginx:1.25", namespace="staging",
            replicas=2, port=8080,
        )
        assert manifest["kind"] == "Deployment"
        assert manifest["metadata"]["name"] == "test-app"
        assert manifest["metadata"]["namespace"] == "staging"
        assert manifest["spec"]["replicas"] == 2
        container = manifest["spec"]["template"]["spec"]["containers"][0]
        assert container["image"] == "nginx:1.25"
        assert container["ports"][0]["containerPort"] == 8080

    def test_generate_deployment_with_env_vars(self) -> None:
        """Environment variables should appear in the container spec."""
        manifest = self.generator.generate_deployment(
            name="app", image="app:v1",
            env_vars={"DATABASE_URL": "postgres://db:5432/mydb", "LOG_LEVEL": "debug"},
        )
        env = manifest["spec"]["template"]["spec"]["containers"][0]["env"]
        env_dict = {e["name"]: e["value"] for e in env}
        assert env_dict["DATABASE_URL"] == "postgres://db:5432/mydb"
        assert env_dict["LOG_LEVEL"] == "debug"

    def test_generate_service(self) -> None:
        """Generate a Service manifest."""
        svc = self.generator.generate_service(
            name="web", namespace="prod", port=80, target_port=3000,
            service_type="LoadBalancer",
        )
        assert svc["kind"] == "Service"
        assert svc["spec"]["type"] == "LoadBalancer"
        assert svc["spec"]["ports"][0]["targetPort"] == 3000

    def test_generate_ingress(self) -> None:
        """Generate an Ingress manifest."""
        ing = self.generator.generate_ingress(
            name="web", host="myapp.example.com", service_port=80,
        )
        assert ing["kind"] == "Ingress"
        assert ing["spec"]["rules"][0]["host"] == "myapp.example.com"

    def test_generate_hpa(self) -> None:
        """Generate a HorizontalPodAutoscaler manifest."""
        hpa = self.generator.generate_hpa(
            name="web", min_replicas=1, max_replicas=20, target_cpu=60,
        )
        assert hpa["kind"] == "HorizontalPodAutoscaler"
        assert hpa["spec"]["minReplicas"] == 1
        assert hpa["spec"]["maxReplicas"] == 20

    def test_render_and_parse_yaml(self) -> None:
        """Round-trip: generate → render YAML → parse back."""
        original = self.generator.generate_deployment(name="rt", image="img:1")
        yaml_str = self.generator.render_yaml(original)
        parsed = self.generator.parse_yaml(yaml_str)
        assert parsed["metadata"]["name"] == "rt"
        assert parsed["spec"]["template"]["spec"]["containers"][0]["image"] == "img:1"

    def test_save_manifest(self, tmp_path) -> None:
        """Save a manifest and verify the file content."""
        manifest = self.generator.generate_deployment(name="saved", image="x:1")
        path = tmp_path / "out.yaml"
        self.generator.save_manifest(manifest, str(path))
        loaded = yaml.safe_load(path.read_text())
        assert loaded["metadata"]["name"] == "saved"

    def test_readiness_and_liveness_probes(self) -> None:
        """Probes should be configured on the container."""
        manifest = self.generator.generate_deployment(name="probe", image="p:1", port=9090)
        container = manifest["spec"]["template"]["spec"]["containers"][0]
        assert container["readinessProbe"]["httpGet"]["port"] == 9090
        assert container["livenessProbe"]["httpGet"]["port"] == 9090
