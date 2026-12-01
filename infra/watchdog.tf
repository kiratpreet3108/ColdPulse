resource "aws_lambda_function" "coldpulse_watchdog" {
  function_name = "ColdPulse-Stale-Watchdog"
  role          = data.aws_iam_role.lab_role.arn
  runtime       = "python3.12"
  handler       = "watchdog.lambda_handler"

  filename         = "${path.module}/../backend/watchdog.zip"
  source_code_hash = filebase64sha256("${path.module}/../backend/watchdog.zip")

  timeout     = 30
  memory_size = 128

  environment {
    variables = {
      FRIDGE_TABLE    = aws_dynamodb_table.fridge_state.name
      INCIDENTS_TABLE = aws_dynamodb_table.incidents.name
      SNS_TOPIC_ARN   = aws_sns_topic.coldpulse_alerts.arn
    }
  }

  tags = {
    Project = "ColdPulse"
    Purpose = "Detect stale fridge readings and escalate incidents"
  }
}

resource "aws_cloudwatch_event_rule" "watchdog_schedule" {
  name                = "ColdPulse-Watchdog-Schedule"
  description         = "Run stale fridge monitoring every five minutes"
  schedule_expression = "rate(5 minutes)"
}

resource "aws_cloudwatch_event_target" "watchdog_target" {
  rule      = aws_cloudwatch_event_rule.watchdog_schedule.name
  target_id = "ColdPulseWatchdogLambda"
  arn       = aws_lambda_function.coldpulse_watchdog.arn
}

resource "aws_lambda_permission" "allow_eventbridge_watchdog" {
  statement_id  = "AllowEventBridgeWatchdog"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.coldpulse_watchdog.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.watchdog_schedule.arn
}

output "watchdog_function_name" {
  value = aws_lambda_function.coldpulse_watchdog.function_name
}
