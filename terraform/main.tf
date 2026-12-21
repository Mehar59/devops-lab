terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.75.0"
    }
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "5.16.0"
    }
  }

    backend "s3" {
    bucket = "devops-sre-lab-01"
    key    = "terraform-dev.tfstate"
    region = "ap-south-2"

    }
}


provider "aws" {
  # Configuration options
#   access_key = local.aws_access_key
#   secret_key = local.aws_secret_key
  region     = local.aws_region
  
}

provider "azurerm" {

}


resource "local_file" "example" {
  content         = local.content
  filename        = "${path.module}/hello.txt"
  file_permission = "0644"
}

resource "local_file" "test" {
  content         = local_file.example.content
  filename        = "${path.module}/test.txt"
  file_permission = "0644"
}


resource "aws_s3_bucket" "example" {
  bucket = "devops-sre-lab-03"

  tags = {
    Name        = "devops-sre"
    Environment = "Dev"
    Application = "DevOps"
  }
#   lifecycle {
#     create_before_destroy = true
#   }
}


resource "aws_s3_bucket" "existing" {
    bucket = "devops-sre-lab-01"
  
}

locals {
  content = "devops class"
aws_region = "ap-south-2"
}

resource "aws_instance" "example" {
  instance_type = "t3.micro"
}

