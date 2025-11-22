"""
Security Stack - KMS Keys, IAM Roles, and Security Groups

Creates:
- KMS key for EBS volume encryption
- IAM roles for EC2 instances with SSM Session Manager support
- Security groups with least privilege access
"""
from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_kms as kms,
    aws_iam as iam,
    CfnOutput,
    RemovalPolicy,
)
from constructs import Construct


class SecurityStack(Stack):
    """Security infrastructure stack"""

    def __init__(
        self, scope: Construct, construct_id: str, vpc: ec2.IVpc, config: dict, **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create KMS key for EBS encryption
        self.ebs_key = kms.Key(
            self,
            "EbsEncryptionKey",
            alias=f"{config['project_name']}-{config['environment']}-ebs",
            description="KMS key for EBS volume encryption",
            enable_key_rotation=True,
            removal_policy=RemovalPolicy.DESTROY,  # Change to RETAIN for production
        )

        # Grant AWS services permission to use the key
        self.ebs_key.add_to_resource_policy(
            iam.PolicyStatement(
                sid="Allow use of the key for EBS",
                actions=[
                    "kms:CreateGrant",
                    "kms:Decrypt",
                    "kms:DescribeKey",
                    "kms:Encrypt",
                    "kms:GenerateDataKey*",
                    "kms:ReEncrypt*",
                ],
                principals=[
                    iam.ServicePrincipal("ec2.amazonaws.com"),
                ],
                resources=["*"],
                conditions={
                    "StringEquals": {
                        "kms:ViaService": [f"ec2.{self.region}.amazonaws.com"]
                    }
                },
            )
        )

        # Create IAM role for Bastion host
        self.bastion_role = iam.Role(
            self,
            "BastionRole",
            role_name=f"{config['project_name']}-{config['environment']}-bastion-role",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"),
            description="IAM role for Bastion host with SSM Session Manager access",
            managed_policies=[
                # SSM instnace policy
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonSSMManagedInstanceCore"
                ),
                # CloudWatch Agent policy
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "CloudWatchAgentServerPolicy"
                ),
            ],
        )

        # Grant KMS key access to the bastion role
        self.ebs_key.grant_encrypt_decrypt(self.bastion_role)

        # Create security group for Bastion host
        self.bastion_security_group = ec2.SecurityGroup(
            self,
            "BastionSecurityGroup",
            vpc=vpc,
            security_group_name=f"{config['project_name']}-{config['environment']}-bastion-sg",
            description="Security group for Bastion host - no inbound access required (SSM only)",
            allow_all_outbound=True,  # Allow outbound for SSM and package updates
        )

        # Add egress rule for HTTPS (SSM Session Manager)
        self.bastion_security_group.add_egress_rule(
            peer=ec2.Peer.any_ipv4(),
            connection=ec2.Port.tcp(443),
            description="Allow HTTPS for SSM Session Manager",
        )

        # Outputs
        CfnOutput(
            self,
            "EbsKeyId",
            value=self.ebs_key.key_id,
            description="KMS Key ID for EBS encryption",
            export_name=f"{config['project_name']}-{config['environment']}-EbsKeyId",
        )

        CfnOutput(
            self,
            "EbsKeyArn",
            value=self.ebs_key.key_arn,
            description="KMS Key ARN for EBS encryption",
        )

        CfnOutput(
            self,
            "BastionRoleArn",
            value=self.bastion_role.role_arn,
            description="Bastion host IAM role ARN",
        )

        CfnOutput(
            self,
            "BastionSecurityGroupId",
            value=self.bastion_security_group.security_group_id,
            description="Bastion host security group ID",
            export_name=f"{config['project_name']}-{config['environment']}-BastionSgId",
        )
