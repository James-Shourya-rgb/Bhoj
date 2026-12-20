#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
aws sts get-caller-identity
sam validate --template-file template.yaml
read -rsp "Choose a staff key (24+ letters or digits): " key
echo
[[ "$key" =~ ^[a-zA-Z0-9_-]{24,}$ ]] || exit 1
sam deploy --template-file template.yaml --stack-name bhoj-demo --resolve-s3 --capabilities CAPABILITY_IAM --parameter-overrides "StaffKey=$key" --no-fail-on-empty-changeset
url=$(aws cloudformation describe-stacks --stack-name bhoj-demo --query 'Stacks[0].Outputs[0].OutputValue' --output text)
curl -fsS --retry 4 "$url" | grep -q Bhoj
curl -fsS --retry 4 -H "x-bhoj-key: $key" "${url%/}/api" | python3 -c 'import sys,json; assert "impact" in json.load(sys.stdin)'
echo "Verified Bhoj at $url"
