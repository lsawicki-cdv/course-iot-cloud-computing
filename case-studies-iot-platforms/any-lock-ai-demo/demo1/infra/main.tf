terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }
}

provider "aws" {
  region = "eu-north-1"
}

data "aws_caller_identity" "current" {}

resource "aws_dynamodb_table" "events" {
  name         = "anylock-demo-events"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "lockId"
  range_key    = "eventKey" # {ts}#{event}

  attribute {
    name = "lockId"
    type = "S"
  }

  attribute {
    name = "eventKey"
    type = "S"
  }

  ttl {
    attribute_name = "expiresAt"
    enabled        = true
  }
}
