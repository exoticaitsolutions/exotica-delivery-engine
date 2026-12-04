# State bucket is created by 06-platform/bootstrap/client-account.yaml.
bucket       = "acme-orders-prod-tfstate-<account-id>"
key          = "acme-orders/prod.tfstate"
region       = "ap-south-1"
encrypt      = true
use_lockfile = true
