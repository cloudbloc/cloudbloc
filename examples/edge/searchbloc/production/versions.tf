terraform {
  required_version = ">= 1.9"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.1"
    }
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
  }
}
