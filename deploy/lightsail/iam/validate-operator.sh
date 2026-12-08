#!/usr/bin/env bash
# Read-only check of the scoped TraceLens operator identity. Creates and changes nothing.
#   ~/aws-cli/aws login --profile tracelens-operator --region ap-southeast-2
#   bash deploy/lightsail/iam/validate-operator.sh [profile]
set -uo pipefail
export AWS_PROFILE=${1:-tracelens-operator} PATH="$PATH:$HOME/aws-cli"
R=ap-southeast-2; ok=0; bad=0
pass() { ok=$((ok+1)); echo "PASS  $*"; }
fail() { bad=$((bad+1)); echo "FAIL  $*"; }

arn=$(aws sts get-caller-identity --query Arn --output text 2>&1) || { echo "Not signed in: $arn"; exit 2; }
case "$arn" in
  *:user/tracelens-operator) pass "signed in as the operator user (not root)" ;;
  *) fail "caller is '${arn##*:}', expected user/tracelens-operator" ;;
esac

allowed() { local d=$1; shift; if out=$(aws "$@" 2>&1); then pass "$d"; else fail "$d: $(echo "$out" | tail -1)"; fi; }
denied()  { local d=$1; shift; out=$(aws "$@" 2>&1); if grep -qiE 'AccessDenied|UnauthorizedOperation|not authorized' <<<"$out"; then pass "$d is denied"; else fail "$d was not denied: $(echo "$out" | tail -1)"; fi; }

allowed "get-instance tracelens-1"     lightsail get-instance --region $R --instance-name tracelens-1 --query instance.state.name
allowed "get-static-ip tracelens-ip"   lightsail get-static-ip --region $R --static-ip-name tracelens-ip --query staticIp.isAttached
allowed "get-instance-port-states"     lightsail get-instance-port-states --region $R --instance-name tracelens-1
allowed "get-instance-metric-data"     lightsail get-instance-metric-data --region $R --instance-name tracelens-1 --metric-name CPUUtilization --period 3600 --start-time "$(date -u -v-3H +%FT%TZ 2>/dev/null || date -u -d '-3 hours' +%FT%TZ)" --end-time "$(date -u +%FT%TZ)" --unit Percent --statistics Average
allowed "inventory in another region"  lightsail get-instances --region us-east-1 --query 'length(instances)'
denied  "iam:ListUsers"                iam list-users
denied  "ec2:DescribeInstances"        ec2 describe-instances --region $R
# A write outside Sydney with an invalid bundle: denied by IAM before any validation, so nothing can be created.
denied  "Lightsail create outside ap-southeast-2" lightsail create-instances --region us-east-1 --instance-names tracelens-permission-probe --availability-zone us-east-1a --blueprint-id ubuntu_24_04 --bundle-id does-not-exist

echo; echo "$ok passed, $bad failed"
[ "$bad" = 0 ] && echo "operator identity OK"
