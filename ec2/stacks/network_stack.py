"""
Network Stack - VPC and Networking Infrastructure

Creates a VPC with:
- Public and private subnets across multiple AZs
- NAT Gateways for private subnet internet access
- VPC Flow Logs to CloudWatch
- Proper CIDR allocation and subnet isolation
"""
from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_logs as logs,
    aws_iam as iam,
    CfnOutput,
    RemovalPolicy,
)
from constructs import Construct


class NetworkStack(Stack):
    """Network infrastructure stack"""

    def __init__(self, scope: Construct, construct_id: str, config: dict, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create VPC with public and private subnets
        self.vpc = ec2.Vpc(
            self,
            "VPC",
            vpc_name=f"{config['project_name']}-{config['environment']}-vpc",
            ip_addresses=ec2.IpAddresses.cidr(config['vpc_cidr']),
            max_azs=config['max_azs'],
            nat_gateways=config['max_azs'],  # One NAT gateway per AZ for high availability
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
            ],
            enable_dns_hostnames=True,
            enable_dns_support=True,
        )

        # Create VPC Flow Logs if enabled
        if config['enable_flow_logs']:
            # Create CloudWatch Log Group for VPC Flow Logs
            flow_logs_group = logs.LogGroup(
                self,
                "VpcFlowLogsGroup",
                log_group_name=f"/aws/vpc/{config['project_name']}-{config['environment']}",
                retention=logs.RetentionDays.ONE_MONTH,
                removal_policy=RemovalPolicy.DESTROY,
            )

            # Create IAM role for VPC Flow Logs
            flow_logs_role = iam.Role(
                self,
                "VpcFlowLogsRole",
                assumed_by=iam.ServicePrincipal("vpc-flow-logs.amazonaws.com"),
            )

            # VPC Flow Logs
            ec2.FlowLog(
                self,
                "VpcFlowLog",
                resource_type=ec2.FlowLogResourceType.from_vpc(self.vpc),
                destination=ec2.FlowLogDestination.to_cloud_watch_logs(
                    flow_logs_group, flow_logs_role
                ),
                traffic_type=ec2.FlowLogTrafficType.ALL,
            )

        # Outputs
        CfnOutput(
            self,
            "VpcId",
            value=self.vpc.vpc_id,
            description="VPC ID",
            export_name=f"{config['project_name']}-{config['environment']}-VpcId",
        )

        CfnOutput(
            self,
            "VpcCidr",
            value=self.vpc.vpc_cidr_block,
            description="VPC CIDR Block",
        )

        # Output public subnet IDs
        public_subnet_ids = [subnet.subnet_id for subnet in self.vpc.public_subnets]
        CfnOutput(
            self,
            "PublicSubnetIds",
            value=",".join(public_subnet_ids),
            description="Public Subnet IDs",
        )

        # Output private subnet IDs
        private_subnet_ids = [subnet.subnet_id for subnet in self.vpc.private_subnets]
        CfnOutput(
            self,
            "PrivateSubnetIds",
            value=",".join(private_subnet_ids),
            description="Private Subnet IDs",
        )
