variable "name" {
  description = "Prefix for resource names, e.g. acme-orders-dev."
  type        = string
}

variable "cidr_block" {
  description = "VPC CIDR. Use a different range per environment if they may ever be peered."
  type        = string
  default     = "10.20.0.0/16"
}

variable "az_count" {
  description = "Number of availability zones (2 minimum for ALB and RDS subnet groups)."
  type        = number
  default     = 2

  validation {
    condition     = var.az_count >= 2 && var.az_count <= 3
    error_message = "az_count must be 2 or 3."
  }
}

variable "single_nat_gateway" {
  description = "One NAT gateway for all private subnets (cheaper, dev). False = one per AZ (prod resilience)."
  type        = bool
  default     = true
}

variable "tags" {
  type    = map(string)
  default = {}
}
