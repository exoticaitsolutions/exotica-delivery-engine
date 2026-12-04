output "url" {
  description = "Load balancer URL (use a DNS record + certificate in prod)."
  value       = "${local.https ? "https" : "http"}://${aws_lb.this.dns_name}"
}

output "ecr_repository_url" {
  value = aws_ecr_repository.this.repository_url
}

output "service_name" {
  value = aws_ecs_service.this.name
}

output "task_definition_arn" {
  description = "Latest task definition; the deploy workflow runs migrations with it and then updates the service."
  value       = aws_ecs_task_definition.this.arn
}

output "container_name" {
  value = local.container_name
}

output "service_security_group_id" {
  description = "Allow this group into the database and other private resources."
  value       = aws_security_group.service.id
}

output "private_subnet_ids" {
  value = var.private_subnet_ids
}

output "alb_dns_name" {
  value = aws_lb.this.dns_name
}

output "alb_zone_id" {
  value = aws_lb.this.zone_id
}
