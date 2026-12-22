"""Store lock events from AWS IoT Core in DynamoDB. Spec: specs/lock-events.md."""

import functools
import logging
import os
import re
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

TS_FORMAT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?Z")

MAX_UNIX_SECONDS = 253402300799  # 9999-12-31T23:59:59Z


class InvalidMessage(Exception):
    """The message breaks a rule in the spec."""


@functools.cache
def get_table():
    import boto3  # provided by the Lambda runtime; not needed by the tests

    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def is_utc_timestamp(value):
    if not isinstance(value, str) or not TS_FORMAT.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return False
    return True


def from_legacy(message):
    """Convert {"id", "evt", "t"} to current field names; lockId is the topic's."""
    t = message.get("t")
    if type(t) is not int or not 0 <= t <= MAX_UNIX_SECONDS:
        raise InvalidMessage("t must be a Unix time in seconds")
    ts = datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"lockId": message.get("topicLockId"), "event": message["evt"], "ts": ts}


def parse_message(message):
    """Return the fields to store, or raise InvalidMessage with the reason."""
    if not isinstance(message, dict):
        raise InvalidMessage("payload is not a JSON object")

    legacy = "evt" in message
    if legacy:
        message = from_legacy(message)

    lock_id = message.get("lockId")
    if not isinstance(lock_id, str) or not lock_id:
        raise InvalidMessage("lockId must be a non-empty string")

    event = message.get("event")
    if not isinstance(event, str) or not event:
        raise InvalidMessage("event must be a non-empty string")

    ts = message.get("ts")
    if not is_utc_timestamp(ts):
        raise InvalidMessage("ts must be an ISO 8601 UTC time ending in Z")

    if legacy:  # legacy locks do not report battery
        return {"lockId": lock_id, "event": event, "ts": ts}

    battery = message.get("battery")
    if type(battery) is not int or not 0 <= battery <= 100:
        raise InvalidMessage("battery must be an integer from 0 to 100")

    return {"lockId": lock_id, "event": event, "ts": ts, "battery": battery}


def store(table, message):
    """Write the event once; a repeated delivery leaves the first record as is."""
    item = {**message, "eventKey": f"{message['ts']}#{message['event']}"}
    try:
        table.put_item(Item=item, ConditionExpression="attribute_not_exists(lockId)")
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        pass


def lambda_handler(event, context):
    """Input from the IoT rule: the published JSON message plus `topicLockId`."""
    try:
        message = parse_message(event)
    except InvalidMessage as error:
        logger.warning("Rejected message: %s", error)
        return
    store(get_table(), message)
