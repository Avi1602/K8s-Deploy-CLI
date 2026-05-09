"""Deploy command — rolling update, blue-green, and canary strategies."""

from __future__ import annotations

from enum import Enum
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.table import Table

from k8s_deploy.core.manifest import ManifestGenerator
from k8s_deploy.core.strategy import DeploymentStrategy, StrategyType
from k8s_deploy.core.health import HealthChecker
from k8s_deploy.utils.logger import get_logger
from k8s_deploy.utils.validators import validate_image, validate_namespace

console = Console()
logger = get_logger(__name__)

app = typer.Typer(no_args_is_help=True)


class Strategy(str, Enum):
    """Supported deployment strategies."""

    ROLLING = "rolling"
    BLUE_GREEN = "blue-green"
    CANARY = "canary"


@app.callback(invoke_without_command=True)
def deploy(
    image: str = typer.Option(..., "--image", "-i", help="Container image to deploy"),
    namespace: str = typer.Option("default", "--namespace", "-n", help="Target namespace"),
    strategy: Strategy = typer.Option(Strategy.ROLLING, "--strategy", "-s", help="Deployment strategy"),
    replicas: int = typer.Option(3, "--replicas", "-r", help="Number of replicas"),
    port: int = typer.Option(8080, "--port", "-p", help="Container port"),
    max_surge: str = typer.Option("25%", "--max-surge", help="Max surge for rolling update"),
    max_unavailable: str = typer.Option("0", "--max-unavailable", help="Max unavailable pods"),
    canary_weight: int = typer.Option(10, "--canary-weight", help="Initial canary traffic weight (%)"),
    canary_steps: int = typer.Option(5, "--canary-steps", help="Number of canary promotion steps"),
    health_check: bool = typer.Option(True, "--health-check/--no-health-check", help="Run health checks"),
    timeout: int = typer.Option(300, "--timeout", "-t", help="Deployment timeout in seconds"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview without applying"),
    output_manifest: Optional[str] = typer.Option(None, "--output", "-o", help="Save manifest to file"),
) -> None:
    """Deploy an application to a Kubernetes cluster."""
    validate_image(image)
    validate_namespace(namespace)

    app_name = image.split("/")[-1].split(":")[0]

    console.print(Panel(
        f"[bold cyan]Deploying[/bold cyan] [green]{image}[/green]\n"
        f"Strategy: [yellow]{strategy.value}[/yellow] | "
        f"Namespace: [magenta]{namespace}[/magenta] | "
        f"Replicas: [blue]{replicas}[/blue]",
        title="🚀 K8s Deploy",
        border_style="cyan",
    ))

    generator = ManifestGenerator()
    manifest = generator.generate_deployment(
        name=app_name,
        image=image,
        namespace=namespace,
        replicas=replicas,
        port=port,
    )

    if output_manifest:
        generator.save_manifest(manifest, output_manifest)
        console.print(f"[green]✓[/green] Manifest saved to {output_manifest}")

    if dry_run:
        console.print("\n[yellow]── Dry Run ──[/yellow]")
        console.print(generator.render_yaml(manifest))
        return

    deploy_strategy = DeploymentStrategy.create(
        strategy_type=StrategyType(strategy.value),
        max_surge=max_surge,
        max_unavailable=max_unavailable,
        canary_weight=canary_weight,
        canary_steps=canary_steps,
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Applying manifest...", total=100)

        progress.update(task, advance=20, description="Validating manifest...")
        deploy_strategy.validate(manifest)

        progress.update(task, advance=30, description=f"Executing {strategy.value} deployment...")
        result = deploy_strategy.execute(manifest, namespace=namespace, timeout=timeout)

        if health_check:
            progress.update(task, advance=30, description="Running health checks...")
            checker = HealthChecker()
            health_result = checker.check_deployment(
                name=app_name,
                namespace=namespace,
                expected_replicas=replicas,
            )
            if not health_result.healthy:
                console.print(f"[red]✗ Health check failed:[/red] {health_result.message}")
                raise typer.Exit(code=1)

        progress.update(task, advance=20, description="Deployment complete!")

    _print_summary(app_name, image, namespace, strategy.value, replicas, result)


def _print_summary(
    name: str,
    image: str,
    namespace: str,
    strategy: str,
    replicas: int,
    result: dict,
) -> None:
    """Print deployment summary table."""
    table = Table(title="Deployment Summary", border_style="green")
    table.add_column("Property", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")

    table.add_row("Application", name)
    table.add_row("Image", image)
    table.add_row("Namespace", namespace)
    table.add_row("Strategy", strategy)
    table.add_row("Replicas", str(replicas))
    table.add_row("Status", result.get("status", "Deployed"))
    table.add_row("Revision", str(result.get("revision", 1)))

    console.print()
    console.print(table)
    console.print("\n[bold green]✓ Deployment completed successfully![/bold green]")
