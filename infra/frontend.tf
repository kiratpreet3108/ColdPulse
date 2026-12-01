# API Gateway HTTP API
resource "aws_apigatewayv2_api" "coldpulse_api" {
  name          = "ColdPulse-API"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"]
    allow_methods = ["POST", "OPTIONS"]
    allow_headers = ["content-type"]
  }

  tags = {
    Project = "ColdPulse"
  }
}

resource "aws_apigatewayv2_integration" "ingestion" {
  api_id                 = aws_apigatewayv2_api.coldpulse_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.coldpulse_ingestion.invoke_arn
  integration_method     = "POST"
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "default" {
  api_id    = aws_apigatewayv2_api.coldpulse_api.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.ingestion.id}"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.coldpulse_api.id
  name        = "$default"
  auto_deploy = true
}

resource "aws_lambda_permission" "allow_api_gateway" {
  statement_id  = "AllowColdPulseApiGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.coldpulse_ingestion.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.coldpulse_api.execution_arn}/*/*"
}

# Existing private S3 bucket is managed separately.
locals {
  dashboard_bucket_name   = "coldpulse-dashboard-992382545159"
  dashboard_bucket_domain = "coldpulse-dashboard-992382545159.s3.us-east-1.amazonaws.com"
}

# CloudFront Origin Access Control
resource "aws_cloudfront_origin_access_control" "dashboard" {
  name                              = "ColdPulse-Dashboard-OAC"
  description                       = "Private access to ColdPulse dashboard bucket"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_distribution" "dashboard" {
  enabled             = true
  comment             = "ColdPulse vaccine monitoring dashboard"
  default_root_object = "index.html"
  price_class         = "PriceClass_100"

  origin {
    domain_name              = local.dashboard_bucket_domain
    origin_id                = "ColdPulseS3Origin"
    origin_access_control_id = aws_cloudfront_origin_access_control.dashboard.id
  }

  default_cache_behavior {
    target_origin_id       = "ColdPulseS3Origin"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    compress               = true
    cache_policy_id        = "658327ea-f89d-4fab-a63d-7e88639e58f6"
  }

  custom_error_response {
    error_code            = 403
    response_code         = 200
    response_page_path    = "/index.html"
    error_caching_min_ttl = 0
  }

  custom_error_response {
    error_code            = 404
    response_code         = 200
    response_page_path    = "/index.html"
    error_caching_min_ttl = 0
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }

  tags = {
    Project = "ColdPulse"
  }
}

output "api_endpoint" {
  value = aws_apigatewayv2_api.coldpulse_api.api_endpoint
}

output "dashboard_bucket" {
  value = local.dashboard_bucket_name
}

output "dashboard_url" {
  value = "https://${aws_cloudfront_distribution.dashboard.domain_name}"
}

output "cloudfront_distribution_id" {
  value = aws_cloudfront_distribution.dashboard.id
}
