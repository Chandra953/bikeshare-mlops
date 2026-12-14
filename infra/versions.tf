terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
  # Remote state with S3-native locking (Terraform 1.10+). Create this bucket once, by hand.
  backend "s3" {
    bucket       = "REPLACE-terraform-state-bucket"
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
      managed_by = "terraform"
      env        = var.env
    }
  }
}
