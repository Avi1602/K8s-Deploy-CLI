"""Status command — view cluster, deployment, and pod status."""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from k8s_deploy.core.cluster import ClusterManager
from k8s_deploy.utils.logger import get_logger

console = Console()
logger = get_logger(__name__)

app = typer.Typer(no_args_is_help=True)


@app.command("cluster")
def cluster_status() -> None:
    """Show cluster overview and node status."""
    cluster = ClusterManager()
    info = cluster.get_cluster_info()

    console.print(Panel(
        f"[bold cyan]Cluster:[/bold cyan] {info.get('name', 'unknown')}\n"
        f"Server: {info.get('server', 'N/A')} | "
        f"Version: {info.get('version', 'N/A')}",
        title="☸ Cluster Status",
        border_style="cyan",
    ))

    nodes = cluster.list_nodes()
    table = Table(title="Nodes", border_style="blue")
    table.add_column("Name", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Roles", style="yellow")
    table.add_column("CPU", justify="right")
    table.add_column("Memory", justify="right")
    table.add_column("Age", style="dim")

    for node in nodes:
        status_style = "green" if node["status"] == "Ready" else "red"
        table.add_row(
            node["name"],
            f"[{status_style}]{node['status']}[/{status_style}]",
            node.get("roles", "worker"),
            node.get("cpu", "—"),
            node.get("memory", "—"),
            node.get("age", "—"),
        )

    console.print(table)


@app.command("pods")
def pod_status(
    namespace: str = typer.Option("default", "--namespace", "-n", help="Target namespace"),
    deployment: Optional[str] = typer.Option(None, "--deployment", "-d", help="Filter by deployment"),
    wide: bool = typer.Option(False, "--wide", "-w", help="Show additional columns"),
) -> None:
    """List pods and their status in a namespace."""
    cluster = ClusterManager()
    pods = cluster.list_pods(namespace=namespace, deployment=deployment)

    table = Table(title=f"Pods in [{namespace}]", border_style="blue")
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Ready", justify="center")
    table.add_column("Status", style="green")
    table.add_column("Restarts", justify="right")
    table.add_column("Age", style="dim")

    if wide:
        table.add_column("Node", style="yellow")
        table.add_column("IP", style="dim")

    for pod in pods:
        status_color = {
            "Running": "green",
            "Pending": "yellow",
            "Failed": "red",
            "CrashLoopBackOff": "red bold",
        }.get(pod["status"], "white")

        row = [
            pod["name"],
            pod.get("ready", "0/1"),
            f"[{status_color}]{pod['status']}[/{status_color}]",
            str(pod.get("restarts", 0)),
            pod.get("age", "—"),
        ]
        if wide:
            row.extend([pod.get("node", "—"), pod.get("ip", "—")])
        table.add_row(*row)

    console.print(table)
    console.print(f"\n[dim]Total: {len(pods)} pod(s)[/dim]")


@app.command("deployments")
def deployment_status(
    namespace: str = typer.Option("default", "--namespace", "-n", help="Target namespace"),
) -> None:
    """List deployments and their status."""
    cluster = ClusterManager()
    deployments = cluster.list_deployments(namespace=namespace)

    table = Table(title=f"Deployments in [{namespace}]", border_style="blue")
    table.add_column("Name", style="cyan")
    table.add_column("Ready", justify="center")
    table.add_column("Up-to-date", justify="center")
    table.add_column("Available", justify="center")
    table.add_column("Strategy", style="yellow")
    table.add_column("Age", style="dim")

    for dep in deployments:
        table.add_row(
            dep["name"],
            dep.get("ready", "0/0"),
            str(dep.get("up_to_date", 0)),
            str(dep.get("available", 0)),
            dep.get("strategy", "RollingUpdate"),
            dep.get("age", "—"),
        )

    console.print(table)
