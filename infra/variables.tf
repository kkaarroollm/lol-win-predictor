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

variable "github_repository" {
  description = "owner/name allowed to deploy from GitHub Actions"
  type        = string
  default     = "kkaarroollm/lol-win-predictor"
}

variable "domain" {
  description = "domain of the app, its DNS is in Cloudflare"
  type        = string
  default     = "suml.karolmarszalek.me"
}
