# Find the newest Ubuntu 26.04 image (AMI) of the region, published by Canonical
data "aws_ssm_parameter" "ubuntu" {
  name = "/aws/service/canonical/ubuntu/server/26.04/stable/current/amd64/hvm/ebs-gp3/ami-id"
}

# Find the availability zones (data centers) of the region
data "aws_availability_zones" "available" {
  state = "available"
}

# Create virtual network (replaces the Azure resource group and virtual network)
resource "aws_vpc" "timescaledb_vpc" {
  cidr_block = "10.0.0.0/16"

  tags = {
    Name = "timescaledb-vpc"
  }
}

# Create subnet (VMs in it get a public IP address, so there is no separate public IP resource)
resource "aws_subnet" "timescaledb_subnet" {
  vpc_id                  = aws_vpc.timescaledb_vpc.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = data.aws_availability_zones.available.names[0]
  map_public_ip_on_launch = true

  tags = {
    Name = "timescaledb-subnet"
  }
}

# Connect the virtual network to the internet (on Azure, every virtual network has this built in)
resource "aws_internet_gateway" "timescaledb_gateway" {
  vpc_id = aws_vpc.timescaledb_vpc.id

  tags = {
    Name = "timescaledb-gateway"
  }
}

# Send the internet traffic of the subnet through the gateway
resource "aws_route_table" "timescaledb_route_table" {
  vpc_id = aws_vpc.timescaledb_vpc.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.timescaledb_gateway.id
  }

  tags = {
    Name = "timescaledb-route-table"
  }
}

resource "aws_route_table_association" "timescaledb_route_table_association" {
  subnet_id      = aws_subnet.timescaledb_subnet.id
  route_table_id = aws_route_table.timescaledb_route_table.id
}

# Create security group (replaces the Azure network security group).
# The API, pgAdmin and PostgreSQL have no real protection of their own,
# so every port is open only to your IP address.
resource "aws_security_group" "timescaledb_sg" {
  name        = "timescaledb-sg"
  description = "Security group of the TimescaleDB VM"
  vpc_id      = aws_vpc.timescaledb_vpc.id

  ingress {
    description = "SSH"
    protocol    = "tcp"
    from_port   = 22
    to_port     = 22
    cidr_blocks = [var.allowed_cidr]
  }

  ingress {
    description = "Flask API"
    protocol    = "tcp"
    from_port   = 5000
    to_port     = 5000
    cidr_blocks = [var.allowed_cidr]
  }

  ingress {
    description = "pgAdmin"
    protocol    = "tcp"
    from_port   = 5050
    to_port     = 5050
    cidr_blocks = [var.allowed_cidr]
  }

  ingress {
    description = "PostgreSQL"
    protocol    = "tcp"
    from_port   = 5432
    to_port     = 5432
    cidr_blocks = [var.allowed_cidr]
  }

  # Allow all outgoing traffic (e.g. to download packages and Docker images)
  egress {
    protocol    = "-1"
    from_port   = 0
    to_port     = 0
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Register the generated public key in EC2 (on Azure, the key comes from ~/.ssh/id_rsa.pub)
resource "aws_key_pair" "timescaledb_key" {
  key_name_prefix = "timescaledb-key-"
  public_key      = tls_private_key.ssh.public_key_openssh
}

# Create virtual machine
resource "aws_instance" "timescaledb_vm" {
  ami                    = nonsensitive(data.aws_ssm_parameter.ubuntu.value)
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.timescaledb_subnet.id
  vpc_security_group_ids = [aws_security_group.timescaledb_sg.id]
  key_name               = aws_key_pair.timescaledb_key.key_name

  # Run the setup script on first boot (Azure: custom_data). Force LF line endings,
  # because Git on Windows may have checked the script out with CRLF
  user_data = replace(file("${path.module}/cloud-init.sh"), "\r\n", "\n")

  # Require IMDSv2 for the instance metadata (the secure version)
  metadata_options {
    http_tokens = "required"
  }

  # Throttle the CPU instead of paying for extra CPU credits
  credit_specification {
    cpu_credits = "standard"
  }

  # A newer Ubuntu image would replace the VM and its data on a later apply
  lifecycle {
    ignore_changes = [ami]
  }

  # 30 GB is the Free Tier limit for EBS
  root_block_device {
    volume_size = 30
    volume_type = "gp3"
  }

  tags = {
    Name = "timescaledb-vm"
  }
}
