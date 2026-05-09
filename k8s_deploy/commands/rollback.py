"""Rollback command — revert deployments to a previous revision."""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from k8s_deploy.core.cluster import ClusterManager
from k8s_deploy.core.health import HealthChecker
from k8s_deploy.utils.logger import get_logger

console = Console()
logger = get_logger(__name__)

app = typer.Typer(no_args_is_help=True)


@app.callback(invoke_without_command=True)
def rollback(
    deployment: str = typer.Option(..., "--deployment", "-d", help="Deployment name"),
    namespace: str = typer.Option("default", "--namespace", "-n", help="Target namespace"),
    revision: Optional[int] = typer.Option(None, "--revision", "-r", help="Target revision (default: previous)"),
    health_check: bool = typer.Option(True, "--health-check/--no-health-check", help="Verify after rollback"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without applying"),
) -> None:
    """Rollback a deployment to a previous revision."""
    cluster = ClusterManager()

    console.print(Panel(
        f"[bold yellow]Rolling back[/bold yellow] [cyan]{deployment}[/cyan]\n"
        f"Namespace: [magenta]{namespace}[/magenta] | "
        f"Revision: [blue]{revision or 'previous'}[/blue]",
        title="🔄 Rollback",
        border_style="yellow",
    ))

    history = cluster.get_revision_history(deployment, namespace)
    _print_history(history)

    if dry_run:
        console.print("\n[yellow]Dry run — no changes applied.[/yellow]")
        return

    target_revision = revision or (history[-1]["revision"] if history else 0)

    result = cluster.rollback_deployment(
        name=deployment,
        namespace=namespace,
        revision=target_revision,
    )

    if health_check:
        console.print("\n[cyan]Running post-rollback health checks...[/cyan]")
        checker = HealthChecker()
        health = checker.check_deployment(name=deployment, namespace=namespace)
        if not health.healthy:
            console.print(f"[red]✗ Health check failed after rollback:[/red] {health.message}")
            raise typer.Exit(code=1)
        console.print("[green]✓ Health check passed.[/green]")

    console.print(
        f"\n[bold green]✓ Rolled back [cyan]{deployment}[/cyan] "
        f"to revision [blue]{target_revision}[/blue][/bold green]"
    )


def _print_history(history: list[dict]) -> None:
    """Print revision history table."""
    table = Table(title="Revision History", border_style="cyan")
    table.add_column("Revision", style="bold", justify="right")
    table.add_column("Image", style="green")
    table.add_column("Created", style="dim")
    table.add_column("Status", style="cyan")

    for entry in history:
        table.add_row(
            str(entry.get("revision", "—")),
            entry.get("image", "—"),
            entry.get("created_at", "—"),
            entry.get("status", "—"),
        )

    console.print()
    console.print(table)
