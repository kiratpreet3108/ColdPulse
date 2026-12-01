data "aws_iam_role" "lab_role" {
  name = "LabRole"
}

resource "aws_lambda_function" "coldpulse_ingestion" {
  function_name = "ColdPulse-Temperature-Ingestion"
  role          = data.aws_iam_role.lab_role.arn
  runtime       = "python3.12"
  handler       = "lambda_function.handler"

  filename         = "${path.module}/../backend/lambda_function.zip"
  source_code_hash = filebase64sha256("${path.module}/../backend/lambda_function.zip")

  timeout     = 30
  memory_size = 256

  environment {
    variables = {
      FRIDGE_TABLE    = aws_dynamodb_table.fridge_state.name
      READINGS_TABLE  = aws_dynamodb_table.readings.name
      INCIDENTS_TABLE = aws_dynamodb_table.incidents.name
      SNS_TOPIC_ARN   = aws_sns_topic.coldpulse_alerts.arn
    }
  }

  tags = {
    Project = "ColdPulse"
    Purpose = "Temperature ingestion"
  }
}

output "lambda_function_name" {
  value = aws_lambda_function.coldpulse_ingestion.function_name
}

output "lambda_function_arn" {
  value = aws_lambda_function.coldpulse_ingestion.arn
}
