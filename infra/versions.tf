terraform {
  required_version = ">= 1.11"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
  # Remote state, locked by a lock file in the bucket itself
  # (generally available since Terraform 1.11). The bucket name
  # is passed in at init time: -backend-config="bucket=..."
  backend "s3" {
    key          = "bikeshare/ml-platform.tfstate"
    region       = "us-west-2"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      project    = "bikeshare-mlops"
      owner      = var.owner
      env        = var.env
      managed_by = "terraform"
    }
  }
}
