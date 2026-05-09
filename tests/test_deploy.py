"""Tests for the deploy command."""

from __future__ import annotations

from typer.testing import CliRunner
from k8s_deploy.cli import app

runner = CliRunner()


class TestDeployCommand:
    """Tests for the deploy CLI command."""

    def test_deploy_dry_run(self) -> None:
        """Dry-run should print the manifest without applying."""
        result = runner.invoke(app, [
            "deploy", "--image", "nginx:latest",
            "--namespace", "default",
            "--strategy", "rolling",
            "--dry-run",
        ])
        assert result.exit_code == 0
        assert "Dry Run" in result.output or "apiVersion" in result.output

    def test_deploy_with_output_file(self, tmp_path) -> None:
        """Saving manifest to a file should succeed in dry-run mode."""
        output_file = tmp_path / "manifest.yaml"
        result = runner.invoke(app, [
            "deploy", "--image", "myapp:v1",
            "--namespace", "staging",
            "--strategy", "rolling",
            "--dry-run",
            "--output", str(output_file),
        ])
        assert result.exit_code == 0
        assert output_file.exists()

    def test_deploy_invalid_image(self) -> None:
        """An invalid image reference should produce an error."""
        result = runner.invoke(app, [
            "deploy", "--image", "!!!invalid!!!",
            "--dry-run",
        ])
        assert result.exit_code != 0

    def test_deploy_invalid_namespace(self) -> None:
        """An invalid namespace should produce an error."""
        result = runner.invoke(app, [
            "deploy", "--image", "nginx:latest",
            "--namespace", "INVALID_NS",
            "--dry-run",
        ])
        assert result.exit_code != 0

    def test_deploy_canary_strategy(self) -> None:
        """Canary strategy dry run should succeed."""
        result = runner.invoke(app, [
            "deploy", "--image", "myapp:v2",
            "--strategy", "canary",
            "--canary-weight", "20",
            "--canary-steps", "4",
            "--dry-run",
        ])
        assert result.exit_code == 0

    def test_deploy_blue_green_strategy(self) -> None:
        """Blue-green strategy dry run should succeed."""
        result = runner.invoke(app, [
            "deploy", "--image", "myapp:v3",
            "--strategy", "blue-green",
            "--dry-run",
        ])
        assert result.exit_code == 0
