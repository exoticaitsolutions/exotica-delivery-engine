variable "project" {
  type = string
}

variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging or prod."
  }
}

variable "aws_region" {
  type = string
}

variable "owner" {
  description = "Team or person responsible, used in tags."
  type        = string
}

variable "vpc_cidr" {
  type = string
}

variable "image_tag" {
  description = "Git SHA of the image to run; set by the deploy workflow."
  type        = string
}

variable "certificate_arn" {
  type    = string
  default = null
}

variable "alarm_emails" {
  type    = list(string)
  default = []
}

variable "monthly_budget_usd" {
  type = number
}
