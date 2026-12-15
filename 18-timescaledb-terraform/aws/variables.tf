variable "region" {
  type        = string
  default     = "eu-west-2"
  description = "AWS region of all resources."
}

variable "instance_type" {
  type        = string
  default     = "t3.micro"
  description = "Size of the VM (1 GB RAM, Free Tier eligible on accounts created after July 2025). On a legacy account where t3.micro is not Free Tier, use t2.micro. If the VM runs out of memory, use t3.small (2 GB RAM): free on accounts created after July 2025 (paid from credits), about $0.02/h on legacy accounts."
}

variable "allowed_cidr" {
  type        = string
  description = "Your public IP as x.x.x.x/32. Only this address can reach the VM (SSH, API, pgAdmin, PostgreSQL)."

  validation {
    condition     = can(cidrhost(var.allowed_cidr, 0))
    error_message = "allowed_cidr must be a CIDR block, for example 203.0.113.10/32."
  }
}
