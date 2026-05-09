"""Main CLI application entry point using Typer."""

from __future__ import annotations

import typer
from rich.console import Console

from k8s_deploy import __version__
from k8s_deploy.commands import config, deploy, logs, rollback, status

console = Console()

app = typer.Typer(
    name="k8s-deploy",
    help="🚀 Production-grade Kubernetes deployment pipeline CLI",
    add_completion=True,
    rich_markup_mode="rich",
    no_args_is_help=True,
)

app.add_typer(deploy.app, name="deploy", help="Deploy applications to Kubernetes")
app.add_typer(rollback.app, name="rollback", help="Rollback deployments to previous versions")
app.add_typer(status.app, name="status", help="View cluster and deployment status")
app.add_typer(logs.app, name="logs", help="Stream and view pod logs")
app.add_typer(config.app, name="config", help="Manage CLI configuration")


@app.callback(invoke_without_command=True)
def main(
    version: bool = typer.Option(False, "--version", "-v", help="Show version and exit"),
) -> None:
    """K8s Deploy CLI — deploy, manage, and rollback Kubernetes workloads."""
    if version:
        console.print(f"[bold cyan]k8s-deploy[/bold cyan] version [green]{__version__}[/green]")
        raise typer.Exit()


if __name__ == "__main__":
    app()
