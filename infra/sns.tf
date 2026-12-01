resource "aws_sns_topic" "coldpulse_alerts" {
  name = "ColdPulse-Temperature-Alerts"

  tags = {
    Project = "ColdPulse"
  }
}

output "sns_topic_arn" {
  value = aws_sns_topic.coldpulse_alerts.arn
}
