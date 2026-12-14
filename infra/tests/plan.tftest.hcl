mock_provider "aws" {
  mock_data "aws_caller_identity" {
    defaults = { account_id = "123456789012" }
  }
  mock_resource "aws_iam_policy" {
    defaults = { arn = "arn:aws:iam::123456789012:policy/x" }
  }
  mock_resource "aws_kms_key" {
    defaults = { arn = "arn:aws:kms:us-west-2:123456789012:key/x" }
  }
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{}" }
  }
}
variables {
  env           = "dev"
  owner         = "ml-platform-team"
  force_destroy = true
}
run "plan" {
  command = plan
  assert {
    condition     = output.dvc_remote_url == "s3://bikeshare-dev-ml-artifacts-123456789012/dvc"
    error_message = "bad dvc url"
  }
}
run "apply" {}
