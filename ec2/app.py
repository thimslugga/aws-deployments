#!/usr/bin/env python3

# The AWS CDK application entry point


import os
import aws_cdk as cdk

import constants

from stacks.network_stack import NetworkStack
from stacks.security_stack import SecurityStack
from stacks.bastion_stack import BastionStack


app = cdk.App()

# Get environment configuration
env = cdk.Environment(
    account=os.environ.get('CDK_DEFAULT_ACCOUNT'),
    region=os.environ.get('CDK_DEFAULT_REGION', 'us-east-1')
)

# Get configuration from context or use defaults
config = {
    'project_name': app.node.try_get_context('project_name') or 'EC2Infrastructure',
    'environment': app.node.try_get_context('environment') or 'dev',
    'vpc_cidr': app.node.try_get_context('vpc_cidr') or '10.0.0.0/16',
    'max_azs': app.node.try_get_context('max_azs') or 2,
    'bastion_instance_type': app.node.try_get_context('bastion_instance_type') or 't3.micro',
    'enable_flow_logs': app.node.try_get_context('enable_flow_logs') or True,
}

# Create stacks
network_stack = NetworkStack(
    app,
    f"{config['project_name']}-Network-{config['environment']}",
    config=config,
    env=env,
    description="Network infrastructure including VPC, subnets, and flow logs"
)

security_stack = SecurityStack(
    app,
    f"{config['project_name']}-Security-{config['environment']}",
    vpc=network_stack.vpc,
    config=config,
    env=env,
    description="Security infrastructure including KMS keys, IAM roles, and security groups"
)

bastion_stack = BastionStack(
    app,
    f"{config['project_name']}-Bastion-{config['environment']}",
    vpc=network_stack.vpc,
    security_group=security_stack.bastion_security_group,
    instance_role=security_stack.bastion_role,
    kms_key=security_stack.ebs_key,
    config=config,
    env=env,
    description="Bastion host with SSM Session Manager support"
)

# Add dependencies
security_stack.add_dependency(network_stack)
bastion_stack.add_dependency(security_stack)

# Add tags to all stacks
for stack in [network_stack, security_stack, bastion_stack]:
    cdk.Tags.of(stack).add('Project', config['project_name'])
    cdk.Tags.of(stack).add('Environment', config['environment'])
    cdk.Tags.of(stack).add('ManagedBy', 'CDK')

app.synth()
