output "artifacts_bucket" {
  value = aws_s3_bucket.artifacts.bucket
}

output "dvc_remote_url" {
  value = "s3://${aws_s3_bucket.artifacts.bucket}/dvc"
}

output "mlflow_artifacts_url" {
  value = "s3://${aws_s3_bucket.artifacts.bucket}/mlflow"
}

output "ecr_repository_url" {
  value = aws_ecr_repository.station_api.repository_url
}

output "training_policy_arn" {
  value = aws_iam_policy.training.arn
}
