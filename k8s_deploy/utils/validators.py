"""Input validators for CLI arguments."""

from __future__ import annotations

import re

import typer


def validate_image(image: str) -> str:
    """Validate a container image reference.

    Accepted formats:
        - ``nginx``
        - ``nginx:latest``
        - ``registry.example.com/org/app:v1.2.3``
        - ``gcr.io/project/image@sha256:abc...``

    Raises:
        typer.BadParameter: If the image string is invalid.
    """
    pattern = r"^[a-zA-Z0-9][\w.\-/]*(?::[a-zA-Z0-9][\w.\-]*)?(?:@sha256:[a-fA-F0-9]{64})?$"
    if not re.match(pattern, image):
        raise typer.BadParameter(
            f"Invalid image reference: '{image}'. "
            "Expected format: [registry/]name[:tag|@sha256:digest]"
        )
    return image


def validate_namespace(namespace: str) -> str:
    """Validate a Kubernetes namespace name.

    Rules (RFC 1123):
        - 1-63 characters
        - Lowercase alphanumeric or '-'
        - Must start and end with alphanumeric

    Raises:
        typer.BadParameter: If the namespace is invalid.
    """
    pattern = r"^[a-z0-9]([a-z0-9\-]{0,61}[a-z0-9])?$"
    if not re.match(pattern, namespace):
        raise typer.BadParameter(
            f"Invalid namespace: '{namespace}'. "
            "Must be 1-63 lowercase alphanumeric characters or '-', "
            "starting and ending with an alphanumeric character."
        )
    return namespace


def validate_replicas(replicas: int) -> int:
    """Validate replica count is within a reasonable range."""
    if replicas < 0:
        raise typer.BadParameter("Replica count cannot be negative.")
    if replicas > 1000:
        raise typer.BadParameter("Replica count exceeds maximum of 1000.")
    return replicas


def validate_port(port: int) -> int:
    """Validate a port number."""
    if not 1 <= port <= 65535:
        raise typer.BadParameter(f"Port {port} is out of range (1-65535).")
    return port


def validate_percentage(value: str, field_name: str = "value") -> str:
    """Validate a percentage string like '25%' or an integer string."""
    if value.endswith("%"):
        try:
            pct = int(value[:-1])
            if not 0 <= pct <= 100:
                raise ValueError
        except ValueError:
            raise typer.BadParameter(f"{field_name} must be 0-100% or a positive integer.")
    else:
        try:
            num = int(value)
            if num < 0:
                raise ValueError
        except ValueError:
            raise typer.BadParameter(f"{field_name} must be a percentage (e.g. 25%) or a positive integer.")
    return value
