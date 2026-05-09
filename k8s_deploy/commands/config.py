"""Config command — manage CLI configuration and cluster contexts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from k8s_deploy.utils.logger import get_logger

console = Console()
logger = get_logger(__name__)

CONFIG_DIR = Path.home() / ".k8s-deploy"
CONFIG_FILE = CONFIG_DIR / "config.json"

app = typer.Typer(no_args_is_help=True)


def _load_config() -> dict:
    """Load configuration from disk."""
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    return {"contexts": {}, "current_context": None, "defaults": {}}


def _save_config(config: dict) -> None:
    """Persist configuration to disk."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")


@app.command("set-context")
def set_context(
    name: str = typer.Option(..., "--name", help="Context name"),
    provider: str = typer.Option(..., "--provider", help="Cloud provider (aws, azure, gcp)"),
    cluster: str = typer.Option(..., "--cluster", help="Cluster name"),
    region: str = typer.Option("", "--region", help="Cloud region"),
    namespace: str = typer.Option("default", "--namespace", "-n", help="Default namespace"),
) -> None:
    """Create or update a cluster context."""
    config = _load_config()
    config["contexts"][name] = {
        "provider": provider,
        "cluster": cluster,
        "region": region,
        "namespace": namespace,
    }
    if config["current_context"] is None:
        config["current_context"] = name
    _save_config(config)
    console.print(f"[green]✓[/green] Context [cyan]{name}[/cyan] saved.")


@app.command("use-context")
def use_context(
    name: str = typer.Argument(..., help="Context name to activate"),
) -> None:
    """Switch the active cluster context."""
    config = _load_config()
    if name not in config.get("contexts", {}):
        console.print(f"[red]✗ Context '{name}' not found.[/red]")
        raise typer.Exit(code=1)
    config["current_context"] = name
    _save_config(config)
    console.print(f"[green]✓[/green] Switched to context [cyan]{name}[/cyan].")


@app.command("list")
def list_contexts() -> None:
    """List all configured contexts."""
    config = _load_config()
    contexts = config.get("contexts", {})

    if not contexts:
        console.print("[yellow]No contexts configured. Use 'config set-context' to add one.[/yellow]")
        return

    table = Table(title="Configured Contexts", border_style="cyan")
    table.add_column("", width=2)
    table.add_column("Name", style="cyan")
    table.add_column("Provider", style="yellow")
    table.add_column("Cluster", style="green")
    table.add_column("Region", style="dim")
    table.add_column("Namespace")

    current = config.get("current_context")
    for name, ctx in contexts.items():
        marker = "→" if name == current else ""
        table.add_row(
            marker, name, ctx["provider"], ctx["cluster"],
            ctx.get("region", "—"), ctx.get("namespace", "default"),
        )

    console.print(table)


@app.command("set-default")
def set_default(
    key: str = typer.Argument(..., help="Config key (e.g. strategy, replicas)"),
    value: str = typer.Argument(..., help="Config value"),
) -> None:
    """Set a default configuration value."""
    config = _load_config()
    config.setdefault("defaults", {})[key] = value
    _save_config(config)
    console.print(f"[green]✓[/green] Default [cyan]{key}[/cyan] = [yellow]{value}[/yellow]")


@app.command("show")
def show_config() -> None:
    """Display current configuration."""
    config = _load_config()
    current = config.get("current_context")

    if current and current in config.get("contexts", {}):
        ctx = config["contexts"][current]
        console.print(f"[bold]Active context:[/bold] [cyan]{current}[/cyan]")
        console.print(f"  Provider : [yellow]{ctx['provider']}[/yellow]")
        console.print(f"  Cluster  : [green]{ctx['cluster']}[/green]")
        console.print(f"  Region   : {ctx.get('region', '—')}")
        console.print(f"  Namespace: {ctx.get('namespace', 'default')}")
    else:
        console.print("[yellow]No active context.[/yellow]")

    defaults = config.get("defaults", {})
    if defaults:
        console.print("\n[bold]Defaults:[/bold]")
        for k, v in defaults.items():
            console.print(f"  {k}: [yellow]{v}[/yellow]")
