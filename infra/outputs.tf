output "app_url" {
  value = "https://${var.domain}"
}

output "data_bucket" {
  value = aws_s3_bucket.data.bucket
}

output "ecr" {
  value = { for name, repo in aws_ecr_repository.images : name => repo.repository_url }
}

output "github_role" {
  value = aws_iam_role.github.arn
}

output "load_balancer" {
  description = "target of the CNAME record for the domain in Cloudflare"
  value       = aws_lb.app.dns_name
}

output "certificate_validation" {
  description = "CNAME record to add in Cloudflare once, DNS only"
  value = {
    for o in aws_acm_certificate.app.domain_validation_options :
    o.resource_record_name => o.resource_record_value
  }
}
