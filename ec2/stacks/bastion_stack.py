"""
Bastion Stack - Bastion Host/Jumphost

Creates a bastion host with:
- Latest Amazon Linux 2023 AMI
- IMDSv2 enforced
- Encrypted EBS volumes using KMS
- SSM Session Manager for secure access (no SSH keys needed)
- CloudWatch agent for monitoring
- Deployed in public subnet
"""
from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_iam as iam,
    aws_kms as kms,
    CfnOutput,
)
from constructs import Construct


class BastionStack(Stack):
    """Bastion host stack"""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.IVpc,
        security_group: ec2.ISecurityGroup,
        instance_role: iam.IRole,
        kms_key: kms.IKey,
        config: dict,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # User data for bastion host
        userdata = ec2.UserData.for_linux()
        userdata.add_commands(
            "#!/bin/bash",
            "set -euo pipefail",
            "",
            "dnf update -y",
            "dnf install -y htop tmux vim",
            "",
            "# Install Session Manager plugin",
            "dnf install -y https://s3.amazonaws.com/session-manager-downloads/plugin/latest/linux_64bit/session-manager-plugin.rpm",
            "",
            "# Install CloudWatch agent",
            "dnf install -y amazon-cloudwatch-agent",
            "",
            "# Configure CloudWatch agent",
            "cat > /opt/aws/amazon-cloudwatch-agent/etc/cloudwatch-config.json << 'EOF'",
            "{",
            '  "logs": {',
            '    "logs_collected": {',
            '      "files": {',
            '        "collect_list": [',
            "          {",
            '            "file_path": "/var/log/messages",',
            '            "log_group_name": "/aws/ec2/bastion",',
            '            "log_stream_name": "{instance_id}/messages"',
            "          }",
            "        ]",
            "      }",
            "    }",
            "  }",
            "}",
            "EOF",
            "",
            "# Start CloudWatch agent",
            "/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \\",
            "  -a fetch-config \\",
            "  -m ec2 \\",
            "  -s \\",
            "  -c file:/opt/aws/amazon-cloudwatch-agent/etc/cloudwatch-config.json",
        )

        # Create bastion host
        self.bastion = ec2.Instance(
            self,
            "BastionHost",
            instance_name=f"{config['project_name']}-{config['environment']}-bastion",
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PUBLIC),
            instance_type=ec2.InstanceType(config['bastion_instance_type']),
            machine_image=ec2.MachineImage.latest_amazon_linux2023(
                edition=ec2.AmazonLinuxEdition.STANDARD,
                cpu_type=ec2.AmazonLinuxCpuType.X86_64,
            ),
            security_group=security_group,
            role=instance_role,
            user_data=userdata,
            require_imdsv2=True,  # Enforce IMDSv2 for security
            block_devices=[
                ec2.BlockDevice(
                    device_name="/dev/xvda",
                    volume=ec2.BlockDeviceVolume.ebs(
                        volume_size=10,
                        volume_type=ec2.EbsDeviceVolumeType.GP3,
                        encrypted=True,
                        kms_key=kms_key,
                        delete_on_termination=True,
                    ),
                )
            ],
        )

        # Outputs
        CfnOutput(
            self,
            "BastionInstanceId",
            value=self.bastion.instance_id,
            description="Bastion host instance ID",
            export_name=f"{config['project_name']}-{config['environment']}-BastionInstanceId",
        )

        CfnOutput(
            self,
            "BastionPrivateIp",
            value=self.bastion.instance_private_ip,
            description="Bastion host private IP address",
        )

        CfnOutput(
            self,
            "BastionPublicIp",
            value=self.bastion.instance_public_ip,
            description="Bastion host public IP address (for reference only, use SSM for access)",
        )

        CfnOutput(
            self,
            "SsmConnectCommand",
            value=f"aws ssm start-session --region {self.region} --target {self.bastion.instance_id}",
            description="Command to connect to bastion via SSM Session Manager",
        )

        CfnOutput(
            self,
            "SsmPortForwardCommand",
            value=f"aws ssm start-session --region {self.region} --target {self.bastion.instance_id} --document-name AWS-StartPortForwardingSession --parameters 'portNumber=22,localPortNumber=2222'",
            description="Command to forward SSH port via SSM (example)",
        )
