# ADR 0001: DevOps standard for generated projects

- Status: accepted
- Date: 2026-12-04
- Decided by: Rohitash (CTO)

## Context

ADE starts projects: it turns requirements into a starter repo that the
delivery team then owns. Projects come in many shapes (backend only, full
stack, scrapers, AI agents, dashboards) and new shapes will keep appearing.
Until now the architecture agent picked one `compute.model` per project and
`04-devops/` held one workflow per project type. That cannot describe a
project with an API and a frontend, and every new project type needed new
DevOps code.

## Decision

1. **Deploy units, not project types.** A project is a set of deploy units.
   Each unit uses one pattern from a fixed catalogue: `ecs-service`,
   `lambda-api`, `lambda-worker`, `ecs-scheduled`, `static-site`. Shared
   resources (`rds_postgres`, `s3_bucket`, `sqs_queue`) are added separately.
   A new project type is a new combination, not new DevOps code.
2. **`deploy.yaml` is the single source.** The architecture agent writes it;
   `06-platform/deploy-manifest/validate_manifest.py` checks it with fixed
   rules before anything is generated. Terraform and workflows follow it.
3. **Platform code lives in `06-platform/` inside the ADE repo** (for now).
   ADE **copies** the Terraform modules and workflow templates into each
   generated repo and records the platform version in
   `infra/PLATFORM_VERSION`. Generated repos do not reference the ADE repo
   at run time, so they need no access to it and the team owns all code.
   Platform changes reach existing projects only when the team re-copies a
   newer version on purpose.
4. **Terraform** for infrastructure, AWS provider, state in S3 in the client
   account with S3 native locking (`use_lockfile`, Terraform >= 1.10), one
   state file per environment.
5. **Environments:** `dev` and `prod` always, `staging` optional. One image
   per commit SHA moves between environments; it is never rebuilt.
6. **Frontend default:** static export on S3 + CloudFront. Server-side
   rendering runs as an `ecs-service` only when the project needs it.
7. **Access:** GitHub OIDC into the client account. Per project and
   environment there is a plan role (read-only) and an apply role (scoped),
   created by `06-platform/bootstrap/client-account.yaml`. No long-lived AWS
   keys in GitHub. This replaces `07-aws-setup/client-deploy-role.json`.
8. **Pipeline:** every PR runs lint, types, tests, secret scan, dependency
   audit and `terraform plan`. Merge to `main` deploys to dev. Prod (and
   staging) deploy by manual run with GitHub Environment approval.
   Database migrations run as a one-off ECS task before the service update;
   migrations must be backward compatible so rollback is "deploy the
   previous task definition".
9. **ADE never runs `terraform apply`.** It generates and validates; the
   team runs the first deploy after bootstrapping the client account.

## Consequences

- The architecture agent's output changes from a single `compute.model` to a
  `deploy.yaml` (follow-up work).
- Each pattern needs one Terraform module and one deploy path. Built first:
  `network`, `ecs_cluster`, `ecs_service`, `rds_postgres`, `observability`.
  `static-site`, `lambda-*`, `ecs-scheduled`, `s3_bucket`, `sqs_queue`
  follow; the validator warns when a manifest uses a pattern not built yet.
- Copying means fixes to the platform must be re-applied to existing
  projects by hand. Accepted: projects are owned by teams after handover,
  and silent upstream changes to deployed infrastructure are worse.
- Moving `06-platform/` to its own repo later is a folder move; generated
  repos are unaffected because they hold copies.
