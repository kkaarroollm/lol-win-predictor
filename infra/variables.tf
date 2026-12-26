variable "region" {
  type    = string
  default = "eu-north-1"
}

variable "project" {
  type    = string
  default = "lol-win-predictor"
}

variable "image_tag" {
  description = "tag of the app and jobs images in ECR"
  type        = string
  default     = "latest"
}

# the repository uses immutable subjects, so the token names owner and repo with their ids
# (gh api repos/OWNER/REPO/actions/oidc/customization/sub)
variable "github_subject" {
  description = "subject prefix of the GitHub OIDC token for this repository"
  type        = string
  default     = "repo:kkaarroollm@120345651/lol-win-predictor@1511289680"
}

variable "domain" {
  description = "domain of the app, its DNS is in Cloudflare"
  type        = string
  default     = "suml.karolmarszalek.me"
}
