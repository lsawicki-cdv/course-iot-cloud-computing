"""Static checks on the Terraform files. No AWS calls."""

import re
from pathlib import Path

INFRA = Path(__file__).resolve().parents[1] / "infra"


def terraform():
    text = "\n".join(p.read_text() for p in sorted(INFRA.glob("*.tf")))
    return re.sub(r"[ \t]+", " ", text)


def test_table_keys_match_handler_and_ttl_is_set():
    text = terraform()
    assert 'name = "anylock-demo-events"' in text
    assert 'billing_mode = "PAY_PER_REQUEST"' in text
    assert 'hash_key = "lockId"' in text
    assert 'range_key = "eventKey"' in text
    assert 'attribute_name = "expiresAt"' in text


def test_only_expected_iam_actions_are_granted():
    actions = set(re.findall(r'"((?:dynamodb|logs|lambda|iot|iam|sts|s3|kms):[^"]+)"', terraform()))
    assert actions == {
        "dynamodb:PutItem",
        "logs:CreateLogStream",
        "logs:PutLogEvents",
        "sts:AssumeRole",
        "lambda:InvokeFunction",
    }


def test_iot_rule_invokes_lambda():
    text = terraform()
    assert "SELECT *, topic(2) AS topicLockId FROM 'anylock/+/events'" in text
    assert 'principal = "iot.amazonaws.com"' in text
    assert "source_arn = aws_iot_topic_rule.lock_events.arn" in text


def test_alarm_on_lambda_errors_notifies_email():
    text = terraform()
    alarm = text[text.index('resource "aws_cloudwatch_metric_alarm"') :]
    assert 'namespace = "AWS/Lambda"' in alarm
    assert 'metric_name = "Errors"' in alarm
    assert 'statistic = "Sum"' in alarm
    assert "period = 300" in alarm
    assert "threshold = 1\n" in alarm
    assert 'comparison_operator = "GreaterThanOrEqualToThreshold"' in alarm
    assert "alarm_actions = [aws_sns_topic.alerts.arn]" in alarm
    assert "endpoint = var.alert_email" in text


def test_no_email_address_in_terraform_files():
    assert not re.search(r"[\w.+-]+@[\w-]+\.\w+", terraform())
