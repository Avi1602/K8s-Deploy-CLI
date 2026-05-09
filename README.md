<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:6366f1,100:a78bfa&height=220&section=header&text=K8s%20Deploy%20CLI&fontSize=50&fontColor=ffffff&animation=fadeIn&fontAlignY=35&desc=Production-Grade%20Kubernetes%20Deployment%20Pipeline&descSize=18&descAlignY=55&descColor=e0e7ff" width="100%" />
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" /></a>
  <a href="https://kubernetes.io/"><img src="https://img.shields.io/badge/Kubernetes-Ready-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white" alt="Kubernetes" /></a>
  <a href="https://www.docker.com/"><img src="https://img.shields.io/badge/Docker-Supported-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge" alt="License" /></a>
  <a href="https://github.com/Avi1602/K8s-Deploy-CLI/actions"><img src="https://img.shields.io/badge/CI-Passing-22c55e?style=for-the-badge&logo=githubactions&logoColor=white" alt="CI" /></a>
</p>

<p align="center">
  <b>Deploy, manage, and rollback Kubernetes workloads with confidence.</b><br/>
  A powerful CLI tool with multi-cloud support, intelligent deployment strategies, and rich terminal output.
</p>

---

## 🎬 Demo

<p align="center">
  <img src="https://via.placeholder.com/800x400/6366f1/ffffff?text=K8s+Deploy+CLI+Demo" alt="K8s Deploy CLI Demo" width="80%" />
</p>

> _Replace the placeholder above with an actual demo GIF using [asciinema](https://asciinema.org/) or [terminalizer](https://github.com/faressoft/terminalizer)._

---

## ✨ Features

| Feature | Description |
|---|---|
| 🚀 **Multi-Strategy Deployments** | Rolling update, blue-green, and canary deployment strategies |
| ☁️ **Multi-Cloud Support** | AWS EKS, Azure AKS, and Google GKE out of the box |
| 🔄 **Intelligent Rollback** | Version-tracked rollback with automatic health verification |
| 📊 **Rich Terminal UI** | Beautiful tables, progress bars, and spinners via Rich |
| 📋 **Manifest Generation** | Generate K8s manifests from battle-tested templates |
| 🩺 **Health Checks** | Automated readiness and liveness probe verification |
| 📜 **Log Streaming** | Real-time pod log streaming with filtering |
| ⚙️ **Config Management** | Persistent configuration with environment overrides |

---

## 📦 Installation

### Using pip

```bash
pip install k8s-deploy-cli
```

### From source

```bash
git clone https://github.com/Avi1602/K8s-Deploy-CLI.git
cd K8s-Deploy-CLI
pip install -e .
```

### Using Docker

```bash
docker build -t k8s-deploy-cli .
docker run --rm -v ~/.kube:/root/.kube k8s-deploy-cli deploy --image myapp:latest
```

---

## 🚀 Quick Start

### 1. Configure your cluster

```bash
k8s-deploy config set-context --provider aws --cluster my-cluster --region us-east-1
```

### 2. Deploy an application

```bash
k8s-deploy deploy --image myapp:v2.0 --namespace production --strategy rolling
```

### 3. Check deployment status

```bash
k8s-deploy status --namespace production
```

### 4. Stream logs

```bash
k8s-deploy logs --pod myapp-7d9b4f5c6-x2k9p --follow
```

### 5. Rollback if needed

```bash
k8s-deploy rollback --deployment myapp --revision 3
```

---

## 🎯 Deployment Strategies

| Strategy | Zero Downtime | Traffic Control | Rollback Speed | Best For |
|---|:---:|:---:|:---:|---|
| **Rolling Update** | ✅ | ❌ | ⚡ Fast | Standard deployments |
| **Blue-Green** | ✅ | ✅ | ⚡ Instant | Mission-critical apps |
| **Canary** | ✅ | ✅ | ⚡ Fast | Risk-sensitive releases |

### Rolling Update

```bash
k8s-deploy deploy --image myapp:v2.0 --strategy rolling --max-surge 25% --max-unavailable 0
```

### Blue-Green

```bash
k8s-deploy deploy --image myapp:v2.0 --strategy blue-green --namespace production
```

### Canary

```bash
k8s-deploy deploy --image myapp:v2.0 --strategy canary --canary-weight 10 --canary-steps 5
```

---

## ☁️ Cloud Provider Support

| Provider | Service | Auth Method | Status |
|---|---|---|:---:|
| **AWS** | EKS | IAM / IRSA | ✅ Supported |
| **Azure** | AKS | Service Principal / Managed Identity | ✅ Supported |
| **GCP** | GKE | Service Account / Workload Identity | ✅ Supported |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│                  K8s Deploy CLI                  │
├──────────┬──────────┬──────────┬────────────────┤
│  deploy  │ rollback │  status  │     logs       │
├──────────┴──────────┴──────────┴────────────────┤
│                   Core Engine                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ Cluster  │ │ Manifest │ │    Strategies    │ │
│  │   Ops    │ │ Generator│ │ Rolling|BG|Canary│ │
│  └──────────┘ └──────────┘ └──────────────────┘ │
├─────────────────────────────────────────────────┤
│              Cloud Providers                     │
│      AWS EKS  │  Azure AKS  │  GCP GKE         │
└─────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
K8s-Deploy-CLI/
├── k8s_deploy/
│   ├── cli.py              # Typer-based CLI entry point
│   ├── commands/            # CLI command modules
│   │   ├── deploy.py        # Deploy with strategy selection
│   │   ├── rollback.py      # Rollback with version history
│   │   ├── status.py        # Cluster & pod status tables
│   │   ├── logs.py          # Pod log streaming
│   │   └── config.py        # Configuration management
│   ├── core/                # Business logic
│   │   ├── cluster.py       # Kubernetes cluster operations
│   │   ├── manifest.py      # YAML manifest generation
│   │   ├── health.py        # Health check engine
│   │   └── strategy.py      # Deployment strategy implementations
│   ├── providers/           # Cloud provider integrations
│   │   ├── aws.py           # Amazon EKS
│   │   ├── azure.py         # Azure AKS
│   │   └── gcp.py           # Google GKE
│   ├── templates/           # Kubernetes manifest templates
│   └── utils/               # Shared utilities
├── examples/                # Example deployment configs
├── tests/                   # Test suite
├── Dockerfile               # Container image
└── pyproject.toml           # Project metadata
```

---

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=k8s_deploy --cov-report=term-missing
```

---

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/my-feature`
3. **Commit** your changes: `git commit -m "feat: add my feature"`
4. **Push** to the branch: `git push origin feature/my-feature`
5. **Open** a Pull Request

### Development Setup

```bash
git clone https://github.com/Avi1602/K8s-Deploy-CLI.git
cd K8s-Deploy-CLI
pip install -e ".[dev]"
pre-commit install
```

### Commit Convention

This project follows [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` — New features
- `fix:` — Bug fixes
- `docs:` — Documentation updates
- `test:` — Test additions or changes
- `refactor:` — Code refactoring

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Abhishek Gupta**
- GitHub: [@Avi1602](https://github.com/Avi1602)

---

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:6366f1,100:a78bfa&height=120&section=footer" width="100%" />
</p>
