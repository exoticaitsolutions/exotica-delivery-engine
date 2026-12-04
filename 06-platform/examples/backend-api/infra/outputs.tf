# Read by .github/workflows/deploy.yml (terraform output -json).
output "api_url" {
  value = module.api.url
}

output "api_ecr_repository_url" {
  value = module.api.ecr_repository_url
}

output "cluster_name" {
  value = module.cluster.cluster_name
}

output "api_service_name" {
  value = module.api.service_name
}

output "api_task_definition_arn" {
  value = module.api.task_definition_arn
}

output "api_container_name" {
  value = module.api.container_name
}

output "api_private_subnet_ids" {
  value = module.api.private_subnet_ids
}

output "api_security_group_id" {
  value = module.api.service_security_group_id
}
