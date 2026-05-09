"""Logs command — stream and view pod logs."""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from k8s_deploy.core.cluster import ClusterManager
from k8s_deploy.utils.logger import get_logger

console = Console()
logger = get_logger(__name__)

app = typer.Typer(no_args_is_help=True)


@app.callback(invoke_without_command=True)
def stream_logs(
    pod: str = typer.Option(..., "--pod", "-p", help="Pod name"),
    namespace: str = typer.Option("default", "--namespace", "-n", help="Target namespace"),
    container: Optional[str] = typer.Option(None, "--container", "-c", help="Container name"),
    follow: bool = typer.Option(False, "--follow", "-f", help="Stream logs in real time"),
    tail: int = typer.Option(100, "--tail", help="Number of recent lines to show"),
    since: Optional[str] = typer.Option(None, "--since", help="Show logs since duration (e.g. 1h, 30m)"),
    timestamps: bool = typer.Option(False, "--timestamps", "-t", help="Show timestamps"),
    previous: bool = typer.Option(False, "--previous", help="Show logs from previous container instance"),
) -> None:
    """Stream or view logs from a Kubernetes pod."""
    console.print(Panel(
        f"[bold cyan]Logs for[/bold cyan] [green]{pod}[/green]\n"
        f"Namespace: [magenta]{namespace}[/magenta] | "
        f"Tail: [blue]{tail}[/blue] | "
        f"Follow: [yellow]{follow}[/yellow]",
        title="📜 Pod Logs",
        border_style="cyan",
    ))

    cluster = ClusterManager()

    try:
        log_lines = cluster.get_pod_logs(
            pod_name=pod,
            namespace=namespace,
            container=container,
            follow=follow,
            tail_lines=tail,
            since=since,
            timestamps=timestamps,
            previous=previous,
        )

        if follow:
            console.print("[dim]Streaming logs (Ctrl+C to stop)...[/dim]\n")
            try:
                for line in log_lines:
                    _print_log_line(line, timestamps=timestamps)
            except KeyboardInterrupt:
                console.print("\n[yellow]Log streaming stopped.[/yellow]")
        else:
            for line in log_lines:
                _print_log_line(line, timestamps=timestamps)

    except Exception as exc:
        console.print(f"[red]✗ Failed to fetch logs:[/red] {exc}")
        raise typer.Exit(code=1) from exc


def _print_log_line(line: str, *, timestamps: bool = False) -> None:
    """Print a single log line with optional highlighting."""
    lower = line.lower()
    if "error" in lower or "fatal" in lower or "panic" in lower:
        console.print(f"[red]{line}[/red]")
    elif "warn" in lower:
        console.print(f"[yellow]{line}[/yellow]")
    elif "info" in lower:
        console.print(f"[dim]{line}[/dim]")
    else:
        console.print(line)
