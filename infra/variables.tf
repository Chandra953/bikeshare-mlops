variable "region" {
  type    = string
  default = "us-west-2"
}

variable "env" {
  type        = string
  description = "Environment name: dev, staging or prod"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.env)
    error_message = "env must be dev, staging or prod."
  }
}

variable "owner" {
  type        = string
  description = "Team accountable for this environment's cost"
}

variable "name_prefix" {
  type    = string
  default = "bikeshare"
}

variable "force_destroy" {
  type        = bool
  default     = false
  description = "Let destroy delete non-empty buckets (dev only)"
}
