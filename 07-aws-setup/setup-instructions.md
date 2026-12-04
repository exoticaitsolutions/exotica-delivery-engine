# Exotica IT Solutions — AWS Deploy Role Setup

**Send this to every new client before the first deployment.**
Estimated time: 10–15 minutes.
You only do this once per AWS account.

---

## What This Does

Exotica's CI/CD pipeline deploys your project directly into **your** AWS account.
Your credentials never leave your account. Exotica never stores your AWS keys.

We do this via a cross-account IAM role. You create the role in your account, and our
pipeline assumes it only when deploying. The external ID ensures only Exotica can trigger it.

---

## Prerequisites

- AWS account with admin access (or ability to deploy CloudFormation stacks)
- Your client short name (we will provide this) — e.g. `acme`, `techcorp`
- Exotica AWS Account ID: **`EXOTICA_ACCOUNT_ID_HERE`** ← we fill this in

---

## Step 1 — Deploy the CloudFormation Stack

You have two options:

### Option A — AWS Console (recommended for non-technical clients)

1. Go to **AWS Console → CloudFormation → Create Stack → With new resources**
2. Select "Upload a template file"
3. Upload the `client-deploy-role.json` file we sent you
4. Click **Next**
5. Stack name: `ExoticaDeployRole`
6. Fill in parameters:
   - `ExoticaAWSAccountId`: **`EXOTICA_ACCOUNT_ID_HERE`** (we provide this)
   - `ClientName`: your short name in lowercase (e.g. `acme`) — we tell you what to use
   - `AWSRegion`: your primary region (default `ca-central-1`)
7. Click **Next → Next → Create Stack**
8. Wait ~60 seconds for status to show `CREATE_COMPLETE`

### Option B — AWS CLI

```bash
aws cloudformation deploy \
  --template-file client-deploy-role.json \
  --stack-name ExoticaDeployRole \
  --parameter-overrides \
    ExoticaAWSAccountId=EXOTICA_ACCOUNT_ID_HERE \
    ClientName=YOUR_CLIENT_NAME \
    AWSRegion=ca-central-1 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region ca-central-1
```

---

## Step 2 — Send Exotica the Role ARN

After the stack is created:

1. Go to **CloudFormation → Stacks → ExoticaDeployRole → Outputs**
2. Copy the **RoleARN** output value
   (looks like: `arn:aws:iam::123456789012:role/ExoticaDeployRole`)
3. Send it to your Exotica project contact

That's it. We configure everything else on our end.

---

## Step 3 — Verify (Exotica does this internally)

Exotica will run this verification before the first deploy:

```bash
aws sts assume-role \
  --role-arn arn:aws:iam::YOUR_ACCOUNT_ID:role/ExoticaDeployRole \
  --role-session-name ExoticaVerify \
  --external-id exotica-YOUR_CLIENT_NAME
```

Expected response: JSON with `AssumedRoleUser` and temporary credentials.
If this succeeds, your first deployment can proceed.

---

## What Permissions Does This Grant?

The role gives Exotica permission to manage only the AWS services needed to deploy your project:

| Service | Why |
|---------|-----|
| ECR | Store Docker images for your application |
| ECS / Fargate | Run your application containers |
| RDS | PostgreSQL database (if your project needs one) |
| S3 | Static file hosting / data storage |
| CloudFront | CDN for frontend (if applicable) |
| ALB | Load balancer for your API |
| SecretsManager | Store secrets like DB passwords, API keys |
| IAM (limited) | Create task execution roles for ECS |
| CloudWatch | Application logs |
| EC2 (VPC/SG only) | Security group and network configuration |
| EventBridge | Scheduled tasks (scrapers, batch jobs) |

**No billing access. No account-level permissions. Scoped to deployment only.**

---

## Security Notes

- **External ID:** `exotica-YOUR_CLIENT_NAME` — hardcoded into the role. Without this exact string, the role cannot be assumed.
- **Session duration:** 1 hour maximum per deployment session.
- **Revoke anytime:** Delete the `ExoticaDeployRole` CloudFormation stack to immediately revoke all access.
- **Audit:** All role assumptions appear in your CloudTrail as `sts:AssumeRole` events from Exotica's account.

---

## Troubleshooting

**"Access denied assuming role"**
→ Check that `ExoticaAWSAccountId` matches the value Exotica provided.
→ Check that `ClientName` matches exactly (lowercase, no spaces).

**"Stack creation failed"**
→ Ensure your IAM user/role has `cloudformation:*` and `iam:CreateRole` permissions.
→ Check CloudFormation Events tab for the specific error.

**Role already exists error**
→ If a role named `ExoticaDeployRole` already exists, either delete it or update the stack.

---

## Removing Access

To fully revoke Exotica's deployment access at any time:

```bash
aws cloudformation delete-stack --stack-name ExoticaDeployRole --region ca-central-1
```

Or via Console: CloudFormation → Stacks → ExoticaDeployRole → Delete.

---

*Exotica IT Solutions | London, Ontario, Canada | internal use only*
