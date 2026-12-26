locals {
  jobs = {
    collect = { memory = 1024, schedule = "cron(0 3 * * ? *)" }
    train   = { memory = 2048, schedule = "cron(30 3 * * ? *)" }
  }
  jobs_image = "${aws_ecr_repository.images["jobs"].repository_url}:${var.image_tag}"
}

data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "jobs" {
  statement {
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.data.arn]
  }
  statement {
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${aws_s3_bucket.data.arn}/*"]
  }
  statement {
    actions   = ["ssm:GetParameter"]
    resources = [aws_ssm_parameter.riot_api_key.arn]
  }
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["arn:aws:logs:${var.region}:${local.account_id}:log-group:/aws/lambda/${var.project}-*"]
  }
}

resource "aws_iam_role" "jobs" {
  name               = "${var.project}-jobs"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

resource "aws_iam_role_policy" "jobs" {
  role   = aws_iam_role.jobs.id
  policy = data.aws_iam_policy_document.jobs.json
}

resource "aws_cloudwatch_log_group" "jobs" {
  for_each          = local.jobs
  name              = "/aws/lambda/${var.project}-${each.key}"
  retention_in_days = 14
}

resource "aws_lambda_function" "jobs" {
  for_each      = local.jobs
  function_name = "${var.project}-${each.key}"
  role          = aws_iam_role.jobs.arn
  package_type  = "Image"
  image_uri     = local.jobs_image
  architectures = ["arm64"]
  memory_size   = each.value.memory
  timeout       = 900
  environment {
    variables = {
      LOL_MATCHES            = "${local.data_uri}/matches"
      LOL_REPORTS            = "${local.data_uri}/reports"
      LOL_MODELS_URI         = "${local.data_uri}/models"
      LOL_RIOT_KEY_PARAMETER = aws_ssm_parameter.riot_api_key.name
    }
  }
  depends_on = [aws_cloudwatch_log_group.jobs]
}

data "aws_iam_policy_document" "scheduler_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["scheduler.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "scheduler" {
  name               = "${var.project}-scheduler"
  assume_role_policy = data.aws_iam_policy_document.scheduler_assume.json
}

resource "aws_iam_role_policy" "scheduler" {
  role = aws_iam_role.scheduler.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "lambda:InvokeFunction"
      Resource = [for job in aws_lambda_function.jobs : job.arn]
    }]
  })
}

resource "aws_scheduler_schedule" "jobs" {
  for_each                     = aws_lambda_function.jobs
  name                         = "${var.project}-${each.key}"
  schedule_expression          = local.jobs[each.key].schedule
  schedule_expression_timezone = "Europe/Warsaw"
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = each.value.arn
    role_arn = aws_iam_role.scheduler.arn
    input    = jsonencode({ job = each.key })
    retry_policy {
      maximum_retry_attempts = 0
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "job_failed" {
  for_each            = aws_lambda_function.jobs
  alarm_name          = "${var.project}-${each.key}-failed"
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = each.value.function_name }
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
}
