variable "alert_email" {
  description = "Email address that receives alarm notifications."
  type        = string
}

resource "aws_sns_topic" "alerts" {
  name = "anylock-demo-alerts"
}

# AWS emails a confirmation link; no alerts arrive until it is clicked.
resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  alarm_name          = "anylock-demo-lambda-errors"
  alarm_description   = "Lock events Lambda failed at least once in 5 minutes."
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]

  dimensions = {
    FunctionName = aws_lambda_function.lock_events.function_name
  }
}
