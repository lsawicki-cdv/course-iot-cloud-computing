# IoT rule names allow only letters, digits and underscores.
resource "aws_iot_topic_rule" "lock_events" {
  name        = "anylock_demo_lock_events"
  enabled     = true
  sql         = "SELECT *, topic(2) AS topicLockId FROM 'anylock/+/events'"
  sql_version = "2016-03-23"

  lambda {
    function_arn = aws_lambda_function.lock_events.arn
  }
}

resource "aws_lambda_permission" "iot" {
  statement_id   = "AllowIotRule"
  action         = "lambda:InvokeFunction"
  function_name  = aws_lambda_function.lock_events.function_name
  principal      = "iot.amazonaws.com"
  source_arn     = aws_iot_topic_rule.lock_events.arn
  source_account = data.aws_caller_identity.current.account_id
}
