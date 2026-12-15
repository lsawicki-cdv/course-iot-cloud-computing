#!/bin/bash
#
# Cloud-init script to install Docker and Docker Compose on Ubuntu 26.04
# This script runs automatically when the VM is first created
#

set -e

echo "==============================================="
echo "Creating 2 GB of swap (the VM has 1 GB of RAM)"
echo "==============================================="

fallocate -l 2G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab

echo "==============================================="
echo "Installing Docker and Docker Compose"
echo "==============================================="

# Update package index
apt-get update

# Install prerequisites (python3-psycopg2 from apt: Ubuntu 26.04 blocks system-wide pip install)
apt-get install -y \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    python3 \
    python3-psycopg2

# Add Docker's official GPG key
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg

# Add Docker repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

# Update package index again
apt-get update

# Install Docker Engine, CLI, and Docker Compose plugin
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Add ubuntu to docker group
usermod -aG docker ubuntu

# Enable and start Docker
systemctl enable docker
systemctl start docker

# Verify installation
docker --version
docker compose version

echo "==============================================="
echo "Docker installation completed successfully!"
echo "==============================================="

# Create a working directory
mkdir -p /home/ubuntu/timescaledb-project
chown ubuntu:ubuntu /home/ubuntu/timescaledb-project

echo "Setup complete. You can now deploy TimescaleDB with Docker Compose."
