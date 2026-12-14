variable "region" {
  type    = string
  default = "us-west-2"
}

variable "env" {
  type        = string
  description = "Environment name, e.g. dev or prod"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.env)
    error_message = "env must be dev, staging or prod."
  }
}

variable "name_prefix" {
  type    = string
  default = "bikeshare"
}
