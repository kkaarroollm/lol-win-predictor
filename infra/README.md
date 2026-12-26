# infra

Terraform for everything on AWS, region eu-north-1. The state is kept in an S3 bucket. GitHub Actions share it.

## Files

- `storage.tf`: data bucket, ECR repositories for the app and jobs images, SSM parameter for the Riot API key
- `jobs.tf`: collect and train Lambdas, daily schedules at 03:00 and 03:30, logs, failure alarms
- `app.tf`: ECS Fargate service with the Streamlit app, HTTPS load balancer open only to Cloudflare, certificate for the domain
- `github.tf`: OIDC login for GitHub Actions, no stored keys

## IAM roles

- `lol-win-predictor-scheduler`: used by EventBridge Scheduler, can invoke the two Lambdas
- `lol-win-predictor-jobs`: used by the Lambdas, can read and write the data bucket, read the Riot key and write logs
- `lol-win-predictor-app-execution`: used by ECS to start the app, can pull the image from ECR and write logs
- `lol-win-predictor-app`: used by the Streamlit app, can only read the data bucket
- `lol-win-predictor-github`: used by GitHub Actions on the main branch, can change everything

## Setup

```bash
# terraform does not read aws login sessions yet, export them
export AWS_PROFILE=suml
eval "$(aws configure export-credentials --format env)"

# unique bucket name
BUCKET=lol-win-predictor-tfstate-$(aws sts get-caller-identity --query Account --output text)

# create the bucket and keep old versions of the state
aws s3api create-bucket --bucket $BUCKET --create-bucket-configuration LocationConstraint=eu-north-1
aws s3api put-bucket-versioning --bucket $BUCKET --versioning-configuration Status=Enabled

# pass bucket to terraform
terraform init -backend-config="bucket=$BUCKET"

# create the ecr and ssm
terraform apply -target=aws_ecr_repository.images -target=aws_ssm_parameter.riot_api_key

# pass the RIOT_API_KEY to ssm
aws ssm put-parameter --name /lol/riot-api-key --type SecureString --overwrite --value "$(grep RIOT_API_KEY ../.env | cut -d= -f2)"
```

```bash
# log docker in to ecr
REGISTRY=$(aws sts get-caller-identity --query Account --output text).dkr.ecr.eu-north-1.amazonaws.com
aws ecr get-login-password | docker login --username AWS --password-stdin $REGISTRY

# build both images
docker build --platform linux/arm64 --provenance=false -t $REGISTRY/lol-win-predictor/app:latest ..
docker build --platform linux/arm64 --provenance=false -t $REGISTRY/lol-win-predictor/jobs:latest -f ../Dockerfile.jobs ..
docker push $REGISTRY/lol-win-predictor/app:latest
docker push $REGISTRY/lol-win-predictor/jobs:latest

# request the certificate, then add the record it prints in Cloudflare as a CNAME, DNS only
terraform apply -target=aws_acm_certificate.app
terraform output certificate_validation

# create everything else, waits until the certificate is validated
terraform apply

# upload the games collected locally and the trained model
DATA=lol-win-predictor-$(aws sts get-caller-identity --query Account --output text)
aws s3 sync ../data/matches s3://$DATA/matches --only-show-errors
aws s3 sync ../models s3://$DATA/models/latest --only-show-errors

# restart the app so it loads the model, then open the address
aws ecs update-service --cluster lol-win-predictor --service lol-win-predictor --force-new-deployment > /dev/null

# in Cloudflare add a proxied CNAME from the domain to this address
terraform output load_balancer
terraform output app_url
```
