# Run once per AWS account. Needs the AWS CLI v2 and credentials.
export AWS_REGION=us-west-2
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export STATE_BUCKET="bikeshare-tfstate-$ACCOUNT"

aws s3api create-bucket --bucket "$STATE_BUCKET" \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
aws s3api put-bucket-versioning --bucket "$STATE_BUCKET" \
  --versioning-configuration Status=Enabled
aws s3api put-public-access-block --bucket "$STATE_BUCKET" \
  --public-access-block-configuration "BlockPublicAcls=true,\
IgnorePublicAcls=true,BlockPublicPolicy=true,\
RestrictPublicBuckets=true"

SSE='{"Rules":[{"BucketKeyEnabled":true,'
SSE+='"ApplyServerSideEncryptionByDefault":'
SSE+='{"SSEAlgorithm":"aws:kms"}}]}'
aws s3api put-bucket-encryption --bucket "$STATE_BUCKET" \
  --server-side-encryption-configuration "$SSE"

# Refuse any request that isn't over TLS.
ARN="arn:aws:s3:::$STATE_BUCKET"
POLICY='{"Version":"2012-10-17","Statement":[{"Sid":"TLSOnly",'
POLICY+='"Effect":"Deny","Principal":"*","Action":"s3:*",'
POLICY+="\"Resource\":[\"$ARN\",\"$ARN/*\"],"
POLICY+='"Condition":{"Bool":{"aws:SecureTransport":"false"}}}]}'
aws s3api put-bucket-policy --bucket "$STATE_BUCKET" \
  --policy "$POLICY"
