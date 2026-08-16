#!/usr/bin/env bash
#
# Provision a Mac EC2 instance running the LATEST macOS onto the dedicated Mac
# host, from this Linux box via the AWS CLI.  Going straight to the newest macOS
# means the latest Xcode installs first try (no macOS 15 -> 26 reprovision).
#
#   ./ios/aws_provision.sh
#
# Requires: AWS CLI configured (us-east-1, EC2 perms), an ALLOCATED mac2
# dedicated host, and the `bff-mac` key pair (its .pem at ios/bff-mac.pem).
# Auto-repoints the `awsmac` entry in ~/.ssh/config to the new instance.

set -euo pipefail
export AWS_PAGER="" AWS_DEFAULT_REGION=us-east-1
KEY=bff-mac

echo "== finding an available mac2 dedicated host =="
HOST=$(aws ec2 describe-hosts \
  --query 'Hosts[?State==`available` && HostProperties.InstanceType==`mac2.metal`]|[0].HostId' \
  --output text)
[ "$HOST" = None ] && { echo "No AVAILABLE mac2 host (allocate one, or wait for scrub)."; exit 1; }
AZ=$(aws ec2 describe-hosts --host-ids "$HOST" --query 'Hosts[0].AvailabilityZone' --output text)

SUBNET=$(aws ec2 describe-subnets \
  --filters "Name=availability-zone,Values=$AZ" "Name=default-for-az,Values=true" \
  --query 'Subnets[0].SubnetId' --output text)

MYIP=$(curl -s https://checkip.amazonaws.com)
SG=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=launch-wizard-2" \
  --query 'SecurityGroups[0].GroupId' --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG" --protocol tcp --port 22 \
  --cidr "${MYIP}/32" >/dev/null 2>&1 || true      # ok if the rule already exists

# LATEST macOS arm64 AMI, chosen by highest version number (Tahoe 26.x today).
read AMIID AMINAME < <(aws ec2 describe-images --owners amazon \
  --filters "Name=name,Values=amzn-ec2-macos-*" "Name=architecture,Values=arm64_mac" \
            "Name=state,Values=available" \
  --query 'Images[].[ImageId,Name]' --output text | python3 -c '
import sys, re
rows=[l.split() for l in sys.stdin if l.strip()]
def ver(r):
    m=re.search(r"macos-([0-9]+(?:\.[0-9]+)*)", r[1])
    return tuple(int(x) for x in m.group(1).split(".")) if m else (0,)
r=sorted(rows, key=ver)[-1]; print(r[0], r[1])')

echo "host=$HOST az=$AZ subnet=$SUBNET sg=$SG myip=$MYIP"
echo "latest macOS AMI = $AMIID ($AMINAME)"

echo "== launching onto the host =="
IID=$(aws ec2 run-instances --instance-type mac2.metal --image-id "$AMIID" --key-name "$KEY" \
  --subnet-id "$SUBNET" --security-group-ids "$SG" \
  --placement "HostId=$HOST,Tenancy=host" \
  --block-device-mappings '[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":200,"VolumeType":"gp3"}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=bff-mac}]' \
  --query 'Instances[0].InstanceId' --output text)
echo "launched $IID -- waiting for status checks (mac boot ~10 min)..."
aws ec2 wait instance-status-ok --instance-ids "$IID"
DNS=$(aws ec2 describe-instances --instance-ids "$IID" \
  --query 'Reservations[0].Instances[0].PublicDnsName' --output text)

# repoint awsmac in ~/.ssh/config
if grep -q "Host awsmac" ~/.ssh/config 2>/dev/null; then
  sed -i "s|HostName ec2-.*\.compute-1\.amazonaws\.com|HostName $DNS|" ~/.ssh/config
else
  printf '\nHost awsmac\n    HostName %s\n    User ec2-user\n    IdentityFile %s/ios/bff-mac.pem\n    ServerAliveInterval 60\n    ServerAliveCountMax 10\n    StrictHostKeyChecking accept-new\n' \
    "$DNS" "$(cd "$(dirname "$0")/.." && pwd)" >> ~/.ssh/config
fi
ssh-keygen -R "$DNS" >/dev/null 2>&1 || true

echo "READY: instance $IID on macOS AMI $AMINAME"
echo "  ssh awsmac    (HostName $DNS)"
echo "Next: ssh awsmac 'sw_vers && uname -m'  (expect the latest macOS + arm64)"
