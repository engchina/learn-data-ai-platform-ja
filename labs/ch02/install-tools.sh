#!/usr/bin/env bash
# 第2章：kind・kubectl・Helm・JDK 17・Maven・uv を入れる（Ubuntu、x86_64）
set -euo pipefail
work=$(mktemp -d)
cd "$work"

# kind
curl -fsSLO https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64
curl -fsSLO https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64.sha256sum
sha256sum -c kind-linux-amd64.sha256sum
sudo install -m 755 kind-linux-amd64 /usr/local/bin/kind

# kubectl
curl -fsSLO https://dl.k8s.io/release/v1.35.12/bin/linux/amd64/kubectl
echo "$(curl -fsSL https://dl.k8s.io/release/v1.35.12/bin/linux/amd64/kubectl.sha256)  kubectl" | sha256sum -c
sudo install -m 755 kubectl /usr/local/bin/kubectl

# Helm
curl -fsSLO https://get.helm.sh/helm-v4.3.3-linux-amd64.tar.gz
curl -fsSL https://get.helm.sh/helm-v4.3.3-linux-amd64.tar.gz.sha256sum | sha256sum -c
tar xzf helm-v4.3.3-linux-amd64.tar.gz
sudo install -m 755 linux-amd64/helm /usr/local/bin/helm

# JDK 17、Maven
sudo apt-get update
sudo apt-get install -y openjdk-17-jdk-headless maven

# uv
curl -LsSf https://astral.sh/uv/install.sh | sh
