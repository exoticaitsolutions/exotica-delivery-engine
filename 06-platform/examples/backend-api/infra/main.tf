# Generated from deploy.yaml by ADE (06-platform). Edit freely after handover.
# In a generated repo the modules sit in ./modules; this example points at the
# platform folder so CI can validate it.

terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
  backend "s3" {} # settings in envs/<env>.backend.hcl
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = local.tags
  }
}

locals {
  stack = "${var.project}-${var.environment}"
  tags = {
    project      = var.project
    env          = var.environment
    "ade-stack"  = local.stack
    "managed-by" = "terraform"
    owner        = var.owner
  }
}

module "network" {
  source             = "../../../terraform-modules/network"
  name               = local.stack
  cidr_block         = var.vpc_cidr
  single_nat_gateway = var.environment != "prod"
}

module "cluster" {
  source             = "../../../terraform-modules/ecs_cluster"
  name               = local.stack
  container_insights = var.environment == "prod"
}

module "observability" {
  source             = "../../../terraform-modules/observability"
  name               = local.stack
  alarm_emails       = var.alarm_emails
  monthly_budget_usd = var.monthly_budget_usd
  cost_tag           = { key = "ade-stack", value = local.stack }
}

# unit: api (ecs-service)
module "api" {
  source             = "../../../terraform-modules/ecs_service"
  name               = "${local.stack}-api"
  cluster_arn        = module.cluster.cluster_arn
  vpc_id             = module.network.vpc_id
  public_subnet_ids  = module.network.public_subnet_ids
  private_subnet_ids = module.network.private_subnet_ids
  image_tag          = var.image_tag
  container_port     = 8000
  health_check_path  = "/health"
  cpu                = 512
  memory             = 1024
  min_count          = var.environment == "prod" ? 2 : 1
  max_count          = var.environment == "prod" ? 2 : 1
  certificate_arn    = var.certificate_arn
  require_https      = var.environment == "prod"
  alarm_topic_arn    = module.observability.alarm_topic_arn

  environment = {
    APP_ENV    = var.environment
    LOG_FORMAT = "json"
    DB_HOST    = module.db.host
    DB_PORT    = tostring(module.db.port)
    DB_NAME    = module.db.database_name
  }
  secrets = {
    DB_USER     = { arn = module.db.master_user_secret_arn, key = "username" }
    DB_PASSWORD = { arn = module.db.master_user_secret_arn, key = "password" }
  }
}

# resource: db (rds_postgres)
module "db" {
  source                     = "../../../terraform-modules/rds_postgres"
  name                       = "${local.stack}-db"
  vpc_id                     = module.network.vpc_id
  private_subnet_ids         = module.network.private_subnet_ids
  allowed_security_group_ids = [module.api.service_security_group_id]
  instance_class             = "db.t4g.micro"
  multi_az                   = var.environment == "prod"
  deletion_protection        = var.environment == "prod"
  alarm_topic_arn            = module.observability.alarm_topic_arn
}
