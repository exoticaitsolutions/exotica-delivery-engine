variable "name" {
  description = "Unit name with project and environment, e.g. acme-orders-dev-api. Max 26 characters (ALB/target group name limit with suffixes)."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,25}$", var.name))
    error_message = "name must be lowercase letters, digits and hyphens, 2-26 characters."
  }
}

variable "cluster_arn" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "public_subnet_ids" {
  description = "Subnets for the load balancer."
  type        = list(string)
}

variable "private_subnet_ids" {
  description = "Subnets for the tasks (no public IPs)."
  type        = list(string)
}

variable "image_tag" {
  description = "Image tag in this unit's ECR repository. The deploy workflow passes the git SHA."
  type        = string
}

variable "container_port" {
  type = number
}

variable "health_check_path" {
  type    = string
  default = "/health"
}

variable "cpu" {
  type    = number
  default = 512
}

variable "memory" {
  type    = number
  default = 1024
}

variable "min_count" {
  type    = number
  default = 1
}

variable "max_count" {
  type    = number
  default = 1
}

variable "environment" {
  description = "Plain environment variables (no secrets)."
  type        = map(string)
  default     = {}
}

variable "secrets" {
  description = "Secrets injected at start: ENV_NAME = { arn = secret or SSM parameter ARN, key = JSON key or null }."
  type = map(object({
    arn = string
    key = optional(string)
  }))
  default = {}
}

variable "certificate_arn" {
  description = "ACM certificate for HTTPS. Required when require_https is true."
  type        = string
  default     = null
}

variable "require_https" {
  description = "Fail the plan if no certificate is given. Set true for prod."
  type        = bool
  default     = false
}

variable "log_retention_days" {
  type    = number
  default = 30
}

variable "alarm_topic_arn" {
  description = "SNS topic for alarms (from the observability module). Null disables alarms."
  type        = string
  default     = null
}

variable "task_role_policy_json" {
  description = "Extra IAM policy for the application (S3, SQS, ...). Null for none."
  type        = string
  default     = null
}

variable "tags" {
  type    = map(string)
  default = {}
}
