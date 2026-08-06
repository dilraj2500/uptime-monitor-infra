# Uptime Monitor - AWS Deployment Sketch
# This is a hypothetical deployment architecture for AWS
# Not production-ready, but demonstrates cloud topology thinking

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

# ==================== VARIABLES ====================
variable "app_name" {
  default = "uptime-monitor"
}

variable "environment" {
  default = "production"
}

# ==================== RDS DATABASE ====================
resource "aws_db_instance" "uptime_db" {
  identifier     = "${var.app_name}-db"
  engine         = "postgres"
  engine_version = "15.3"
  instance_class = "db.t3.micro"  # Free tier eligible

  allocated_storage = 20
  username          = "admin"
  password          = random_password.db_password.result
  
  db_name                    = "uptime_db"
  publicly_accessible        = false
  skip_final_snapshot        = true
  backup_retention_period    = 7
  vpc_security_group_ids     = [aws_security_group.db_sg.id]
  
  tags = {
    Name = "${var.app_name}-database"
  }
}

resource "random_password" "db_password" {
  length  = 16
  special = true
}

# ==================== VPC & SECURITY ====================
resource "aws_security_group" "db_sg" {
  name = "${var.app_name}-db-sg"
  
  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]  # In production, restrict to app SG
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "app_sg" {
  name = "${var.app_name}-app-sg"
  
  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# ==================== ECR (Container Registry) ====================
resource "aws_ecr_repository" "backend" {
  name                 = "${var.app_name}-backend"
  image_tag_mutability = "MUTABLE"
  
  image_scanning_configuration {
    scan_on_push = false
  }
}

resource "aws_ecr_repository" "frontend" {
  name                 = "${var.app_name}-frontend"
  image_tag_mutability = "MUTABLE"
}

# ==================== APP RUNNER (Compute) ====================
resource "aws_apprunner_service" "backend" {
  service_name = "${var.app_name}-backend-service"
  
  source_configuration {
    image_repository {
      image_uri            = "${aws_ecr_repository.backend.repository_url}:latest"
      image_repository_type = "ECR"
    }
    auto_deployments_enabled = true
  }
  
  instance_configuration {
    instance_role_arn = aws_iam_role.apprunner_role.arn
    cpu               = "0.25"
    memory            = "512"
  }
  
  network_configuration {
    egress_configuration {
      egress_type       = "VPC"
      vpc_connector_arn = aws_apprunner_vpc_connector.main.arn
    }
  }
  
  tags = {
    Name = "${var.app_name}-backend-service"
  }
}

resource "aws_apprunner_service" "frontend" {
  service_name = "${var.app_name}-frontend-service"
  
  source_configuration {
    image_repository {
      image_uri            = "${aws_ecr_repository.frontend.repository_url}:latest"
      image_repository_type = "ECR"
    }
    auto_deployments_enabled = true
  }
  
  instance_configuration {
    instance_role_arn = aws_iam_role.apprunner_role.arn
    cpu               = "0.25"
    memory            = "512"
  }
}

# ==================== VPC CONNECTOR ====================
resource "aws_apprunner_vpc_connector" "main" {
  vpc_connector_name = "${var.app_name}-vpc-connector"
  subnets            = [aws_subnet.private.id]
  security_groups    = [aws_security_group.app_sg.id]
}

# ==================== VPC & NETWORKING ====================
resource "aws_vpc" "main" {
  cidr_block = "10.0.0.0/16"
}

resource "aws_subnet" "private" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.1.0/24"
  availability_zone = "us-east-1a"
}

# ==================== IAM ROLES ====================
resource "aws_iam_role" "apprunner_role" {
  name = "${var.app_name}-apprunner-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "tasks.apprunner.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "apprunner_policy" {
  name   = "${var.app_name}-apprunner-policy"
  role   = aws_iam_role.apprunner_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "ecr:GetAuthorizationToken",
          "ecr:BatchGetImage",
          "ecr:GetDownloadUrlForLayer"
        ]
        Resource = "*"
      }
    ]
  })
}

# ==================== S3 & CLOUDFRONT (Frontend Static) ====================
resource "aws_s3_bucket" "frontend_bucket" {
  bucket = "${var.app_name}-frontend-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_public_access_block" "frontend_bucket" {
  bucket                  = aws_s3_bucket.frontend_bucket.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_cloudfront_distribution" "frontend" {
  origin {
    domain_name = aws_s3_bucket.frontend_bucket.bucket_regional_domain_name
    origin_id   = "S3"
    
    s3_origin_config {
      origin_access_identity = aws_cloudfront_origin_access_identity.oai.cloudfront_access_identity_path
    }
  }
  
  enabled = true
  
  default_cache_behavior {
    allowed_methods  = ["GET", "HEAD"]
    cached_methods   = ["GET", "HEAD"]
    target_origin_id = "S3"
    
    forwarded_values {
      query_string = false
      
      cookies {
        forward = "none"
      }
    }
    
    viewer_protocol_policy = "redirect-to-https"
    min_ttl                = 0
    default_ttl            = 3600
    max_ttl                = 86400
  }
  
  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }
  
  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

resource "aws_cloudfront_origin_access_identity" "oai" {
  comment = "OAI for ${var.app_name} frontend"
}

resource "aws_s3_bucket_policy" "frontend_policy" {
  bucket = aws_s3_bucket.frontend_bucket.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          AWS = aws_cloudfront_origin_access_identity.oai.iam_arn
        }
        Action   = "s3:GetObject"
        Resource = "${aws_s3_bucket.frontend_bucket.arn}/*"
      }
    ]
  })
}

# ==================== CLOUDWATCH LOGGING ====================
resource "aws_cloudwatch_log_group" "backend_logs" {
  name              = "/aws/apprunner/${var.app_name}-backend"
  retention_in_days = 7
}

# ==================== OUTPUTS ====================
output "backend_url" {
  value       = aws_apprunner_service.backend.service_url
  description = "URL of the deployed backend service"
}

output "frontend_url" {
  value       = "https://${aws_cloudfront_distribution.frontend.domain_name}"
  description = "URL of the frontend served via CloudFront"
}

output "database_endpoint" {
  value       = aws_db_instance.uptime_db.endpoint
  description = "RDS database endpoint"
}

output "ecr_backend_repository" {
  value       = aws_ecr_repository.backend.repository_url
  description = "ECR repository URL for backend images"
}

# ==================== DATA SOURCES ====================
data "aws_caller_identity" "current" {}
