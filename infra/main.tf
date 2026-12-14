data "aws_caller_identity" "current" {}

locals {
  name    = "${var.name_prefix}-${var.env}"
  account = data.aws_caller_identity.current.account_id
  # Bucket names are global; the account ID keeps them unique.
  bucket = "${local.name}-ml-artifacts-${local.account}"
}

# ----- One customer-managed key for the bucket and registry -----
resource "aws_kms_key" "ml" {
  description             = "${local.name} ML artifacts"
  enable_key_rotation     = true
  deletion_window_in_days = 7
}

resource "aws_kms_alias" "ml" {
  name          = "alias/${local.name}-ml"
  target_key_id = aws_kms_key.ml.key_id
}

# ----- Object storage for DVC data and MLflow artifacts -----
resource "aws_s3_bucket" "ml" {
  bucket        = local.bucket
  force_destroy = var.force_destroy
}

resource "aws_s3_bucket_versioning" "ml" {
  bucket = aws_s3_bucket.ml.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "ml" {
  bucket = aws_s3_bucket.ml.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.ml.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "ml" {
  bucket                  = aws_s3_bucket.ml.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "ml" {
  bucket = aws_s3_bucket.ml.id
  rule {
    id     = "expire-old-versions"
    status = "Enabled"
    filter {}
    noncurrent_version_expiration {
      noncurrent_days = 90
    }
  }
}

# ----- Container registry for model images -----
resource "aws_ecr_repository" "station_api" {
  name                 = "${local.name}/station-api"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = var.force_destroy
  image_scanning_configuration {
    scan_on_push = true
  }
  encryption_configuration {
    encryption_type = "KMS"
    kms_key         = aws_kms_key.ml.arn
  }
}

resource "aws_ecr_lifecycle_policy" "station_api" {
  repository = aws_ecr_repository.station_api.name
  policy = jsonencode({
    rules = [
      {
        # Images tagged release-* are what production can roll
        # back to. Rule 2 never touches an image this rule matches.
        rulePriority = 1
        description  = "Keep the last 50 release images"
        selection = {
          tagStatus     = "tagged"
          tagPrefixList = ["release-"]
          countType     = "imageCountMoreThan"
          countNumber   = 50
        }
        action = { type = "expire" }
      },
      {
        rulePriority = 2
        description  = "Keep the last 30 other images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 30
        }
        action = { type = "expire" }
      },
    ]
  })
}

# ----- A role for the training job, with only what it needs -----
data "aws_iam_policy_document" "trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::${local.account}:root"]
    }
  }
}

data "aws_iam_policy_document" "training" {
  statement {
    sid       = "ListOwnPrefixes"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.ml.arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["dvc", "dvc/*", "mlflow", "mlflow/*"]
    }
  }
  statement {
    sid = "ReadWriteOwnPrefixes"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:AbortMultipartUpload",
      "s3:ListMultipartUploadParts",
    ]
    resources = [
      "${aws_s3_bucket.ml.arn}/dvc/*",
      "${aws_s3_bucket.ml.arn}/mlflow/*",
    ]
  }
  statement {
    sid       = "UseBucketKey"
    actions   = ["kms:Decrypt", "kms:GenerateDataKey"]
    resources = [aws_kms_key.ml.arn]
  }
}

resource "aws_iam_role" "training" {
  name               = "${local.name}-training"
  assume_role_policy = data.aws_iam_policy_document.trust.json
}

resource "aws_iam_policy" "training" {
  name   = "${local.name}-training"
  policy = data.aws_iam_policy_document.training.json
}

resource "aws_iam_role_policy_attachment" "training" {
  role       = aws_iam_role.training.name
  policy_arn = aws_iam_policy.training.arn
}
