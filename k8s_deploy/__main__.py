"""Allow running k8s_deploy as a module: python -m k8s_deploy."""

from k8s_deploy.cli import app

if __name__ == "__main__":
    app()
