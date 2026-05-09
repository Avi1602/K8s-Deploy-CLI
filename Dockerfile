FROM python:3.12-slim AS builder

WORKDIR /app

COPY pyproject.toml setup.py README.md ./
COPY k8s_deploy/ ./k8s_deploy/

RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim

LABEL maintainer="Abhishek Gupta"
LABEL description="K8s Deploy CLI - Production-grade Kubernetes deployment pipeline"

COPY --from=builder /install /usr/local

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    curl -LO "https://dl.k8s.io/release/$(curl -Ls https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl" && \
    install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl && \
    rm kubectl && \
    apt-get purge -y curl && \
    apt-get autoremove -y && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

ENTRYPOINT ["k8s-deploy"]
CMD ["--help"]
