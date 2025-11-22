# AWS CDK EC2 Infrastructure

A production-ready AWS CDK Python project that deploys EC2 infrastructure with best practices including:

- **VPC** with public and private subnets across multiple availability zones
- **Bastion Host/Jumphost** with SSM Session Manager for secure access
- **KMS Encryption** for EBS volumes
- **Security Groups** with least privilege access
- **IAM Roles** with proper permissions
- **VPC Flow Logs** to CloudWatch for network monitoring
- **CloudWatch Agent** for instance monitoring

## Architecture

The infrastructure is organized into three stacks:

1. **NetworkStack**: VPC, subnets, NAT gateways, and VPC flow logs
2. **SecurityStack**: KMS keys, IAM roles, and security groups
3. **BastionStack**: Bastion host with SSM Session Manager support

## Prerequisites

- **Python 3.8+**
- **AWS CDK 2.x**: `npm install -g aws-cdk`
- **AWS CLI configured** with appropriate credentials
- **AWS Account** with permissions to create resources

## Project Structure

```
ec2/
├── app.py                      # CDK app entry point
├── cdk.json                    # CDK configuration
├── requirements.txt            # Python dependencies
├── requirements-dev.txt        # Development dependencies
├── .gitignore                  # Git ignore patterns
└── stacks/
    ├── __init__.py
    ├── network_stack.py        # VPC and networking resources
    ├── security_stack.py       # KMS, IAM, security groups
    └── bastion_stack.py        # Bastion host configuration
```

## Setup

1. **Create a virtual environment** (recommended):

   ```bash
   cd ec2
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

2. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

3. **Bootstrap your AWS account** (first time only):

   ```bash
   cdk bootstrap aws://ACCOUNT-ID/REGION
   ```

## Configuration

You can customize the deployment by providing context values in `cdk.json` or via command line:

- `project_name`: Project name prefix (default: `EC2Infrastructure`)
- `environment`: Environment name (default: `dev`)
- `vpc_cidr`: VPC CIDR block (default: `10.0.0.0/16`)
- `max_azs`: Number of availability zones (default: `2`)
- `bastion_instance_type`: Bastion instance type (default: `t3.micro`)
- `enable_flow_logs`: Enable VPC flow logs (default: `true`)

Example with custom context:

```bash
cdk deploy --all --context project_name=MyProject --context environment=prod
```

## Deployment

1. **Review the CloudFormation template**:

   ```bash
   cdk synth
   ```

2. **Deploy all stacks**:

   ```bash
   cdk deploy --all
   ```

   Or deploy individual stacks:

   ```bash
   cdk deploy EC2Infrastructure-Network-dev
   cdk deploy EC2Infrastructure-Security-dev
   cdk deploy EC2Infrastructure-Bastion-dev
   ```

3. **View outputs**:

   After deployment, CDK will output important values including:
   - VPC ID and CIDR
   - Subnet IDs
   - Bastion instance ID
   - SSM connection commands

## Accessing the Bastion Host

The bastion host uses **AWS Systems Manager Session Manager** for secure access without SSH keys or open inbound ports.

### Connect via SSM Session Manager:

```bash
aws ssm start-session --region REGION --target INSTANCE-ID
```

The exact command is provided in the stack outputs after deployment.

### Port Forwarding Example:

To forward a port through the bastion:

```bash
aws ssm start-session \
  --region REGION \
  --target INSTANCE-ID \
  --document-name AWS-StartPortForwardingSession \
  --parameters 'portNumber=22,localPortNumber=2222'
```

## Security Features

### Network Security
- VPC with isolated public and private subnets
- NAT Gateways for outbound internet access from private subnets
- VPC Flow Logs enabled for network traffic monitoring
- Security groups with no inbound rules (SSM only)

### Instance Security
- IMDSv2 enforced on all instances
- EBS volumes encrypted with KMS customer-managed keys
- Automated key rotation enabled
- No SSH keys required (SSM Session Manager)
- CloudWatch agent installed for monitoring

### IAM Security
- Least privilege IAM roles
- Service-specific policies
- Managed policies for SSM and CloudWatch

## Cost Optimization

The default configuration uses cost-effective resources:
- **Bastion**: t3.micro instance (~$7-8/month)
- **NAT Gateway**: ~$32/month per AZ + data transfer
- **VPC**: Free
- **CloudWatch Logs**: Pay per GB ingested and stored

To reduce costs further:
- Reduce `max_azs` to 1 (single NAT Gateway, less HA)
- Stop the bastion when not in use
- Adjust VPC Flow Logs retention period

## Useful CDK Commands

- `cdk ls` - List all stacks
- `cdk synth` - Synthesize CloudFormation template
- `cdk diff` - Compare deployed stack with current state
- `cdk deploy` - Deploy stacks
- `cdk destroy` - Remove all resources
- `cdk docs` - Open CDK documentation

## Cleanup

To remove all deployed resources:

```bash
cdk destroy --all
```

**Note**: Some resources like CloudWatch Log Groups may be retained based on removal policies.

## Best Practices Implemented

✅ **Infrastructure as Code**: All resources defined in CDK
✅ **Encryption**: KMS encryption for EBS volumes with key rotation
✅ **Monitoring**: VPC Flow Logs and CloudWatch agent
✅ **Security**: IMDSv2, SSM Session Manager, least privilege IAM
✅ **High Availability**: Multi-AZ VPC with NAT Gateways
✅ **Networking**: Proper subnet isolation (public/private)
✅ **Tagging**: Consistent tagging for resource management

## Customization

### Adding Additional EC2 Instances

You can extend the `BastionStack` or create new stacks for additional EC2 instances. Reuse the security groups and IAM roles from `SecurityStack`.

### Modifying Security Groups

Edit `stacks/security_stack.py` to add ingress/egress rules as needed for your use case.

### Changing Instance Types

Modify the `bastion_instance_type` context parameter or update the instance type directly in `stacks/bastion_stack.py`.

## Troubleshooting

### CDK Bootstrap Issues

If you encounter bootstrap errors:
```bash
cdk bootstrap aws://$(aws sts get-caller-identity --query Account --output text)/us-east-1
```

### SSM Session Manager Not Working

Ensure:
1. AWS CLI is up to date
2. Session Manager plugin is installed
3. Instance has proper IAM role attached
4. Instance is in a running state

### Deployment Failures

Check CloudFormation events in AWS Console for detailed error messages:
```bash
aws cloudformation describe-stack-events --stack-name STACK-NAME
```

## License

This project is provided as-is for educational and deployment purposes.

## Support

For issues or questions:
1. Check AWS CDK documentation: https://docs.aws.amazon.com/cdk/
2. Review CloudFormation stack events for deployment errors
3. Verify AWS service quotas and limits
