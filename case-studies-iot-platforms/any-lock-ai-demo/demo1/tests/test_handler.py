"""Acceptance criteria from specs/lock-events.md. No AWS calls: the table is a fake."""

import importlib
import logging
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

VALID = {
    "lockId": "LK-042",
    "event": "unlocked",
    "ts": "2026-11-04T10:00:00Z",
    "battery": 85,
}

# The exact message sent by LK-007.
LEGACY = {"id": "LK-007", "evt": "unlocked", "t": 1730714400}


class ConditionalCheckFailed(Exception):
    pass


class FakeTable:
    """In-memory table that behaves like DynamoDB's conditional put_item."""

    def __init__(self):
        self.items = {}
        self.error = None
        exceptions = SimpleNamespace(
            ConditionalCheckFailedException=ConditionalCheckFailed
        )
        self.meta = SimpleNamespace(client=SimpleNamespace(exceptions=exceptions))

    def put_item(self, Item, ConditionExpression=None):
        if self.error:
            raise self.error
        key = (Item["lockId"], Item["eventKey"])
        if key in self.items and ConditionExpression == "attribute_not_exists(lockId)":
            raise ConditionalCheckFailed()
        self.items[key] = dict(Item)


@pytest.fixture
def table():
    return FakeTable()


@pytest.fixture
def send(table, monkeypatch):
    """Deliver a message the way the IoT rule does: the JSON plus topicLockId."""
    handler = importlib.import_module("handler")
    monkeypatch.setattr(handler, "get_table", lambda: table)

    def _send(message, topic_lock_id="LK-042"):
        if isinstance(message, dict):
            message = {**message, "topicLockId": topic_lock_id}
        return handler.lambda_handler(message, None)

    return _send


def without(field):
    return {k: v for k, v in VALID.items() if k != field}


# 1. Store
def test_valid_message_is_stored_with_all_fields(send, table):
    send(VALID)
    assert list(table.items.values()) == [
        {**VALID, "eventKey": "2026-11-04T10:00:00Z#unlocked"}
    ]


@pytest.mark.parametrize("battery", [0, 100])
def test_battery_limits_are_valid(send, table, battery):
    send({**VALID, "battery": battery})
    assert len(table.items) == 1


def test_legacy_message_is_converted_and_stored(send, table):
    send(LEGACY, topic_lock_id="LK-007")
    assert list(table.items.values()) == [
        {
            "lockId": "LK-007",
            "event": "unlocked",
            "ts": "2024-11-04T10:00:00Z",
            "eventKey": "2024-11-04T10:00:00Z#unlocked",
        }
    ]


def test_legacy_lock_id_comes_from_topic_not_message(send, table):
    send({**LEGACY, "id": "LK-999"}, topic_lock_id="LK-007")
    assert [item["lockId"] for item in table.items.values()] == ["LK-007"]


# 2. Keep history
def test_new_timestamp_adds_event_and_keeps_earlier_one(send, table):
    send(VALID)
    before = dict(table.items)
    send({**VALID, "ts": "2026-11-04T11:00:00Z", "battery": 84})
    assert len(table.items) == 2
    assert before.items() <= table.items.items()


# 3. Ignore duplicates
def test_duplicate_delivery_keeps_one_record(send, table):
    send(VALID)
    send(VALID)
    assert len(table.items) == 1


def test_duplicate_does_not_overwrite_first_record(send, table):
    send(VALID)
    send({**VALID, "battery": 10})
    assert [item["battery"] for item in table.items.values()] == [85]


# 4. Reject invalid messages
@pytest.mark.parametrize(
    "message, reason",
    [
        (["a", "list"], "object"),
        (without("lockId"), "lockId"),
        (without("event"), "event"),
        (without("ts"), "ts"),
        (without("battery"), "battery"),
        ({**VALID, "lockId": ""}, "lockId"),
        ({**VALID, "lockId": 42}, "lockId"),
        ({**VALID, "event": ""}, "event"),
        ({**VALID, "event": 7}, "event"),
        ({**VALID, "ts": "yesterday"}, "ts"),
        ({**VALID, "ts": "2026-13-04T10:00:00Z"}, "ts"),
        ({**VALID, "ts": "2026-11-04T10:00:00"}, "ts"),
        ({**VALID, "ts": "2026-11-04T10:00:00+02:00"}, "ts"),
        ({**VALID, "battery": -1}, "battery"),
        ({**VALID, "battery": 101}, "battery"),
        ({**VALID, "battery": 85.5}, "battery"),
        ({**VALID, "battery": "85"}, "battery"),
        ({**VALID, "battery": True}, "battery"),
    ],
)
def test_invalid_message_is_logged_and_not_stored(send, table, caplog, message, reason):
    with caplog.at_level(logging.WARNING):
        send(message)
    assert table.items == {}
    assert reason in caplog.text


@pytest.mark.parametrize(
    "change, topic_lock_id, reason",
    [
        ({}, None, "lockId"),
        ({"evt": ""}, "LK-007", "event"),
        ({"t": None}, "LK-007", "Unix time"),
        ({"t": "1730714400"}, "LK-007", "Unix time"),
        ({"t": True}, "LK-007", "Unix time"),
        ({"t": -1}, "LK-007", "Unix time"),
        ({"t": 1730714400000}, "LK-007", "Unix time"),  # milliseconds
    ],
)
def test_invalid_legacy_message_is_logged_and_not_stored(
    send, table, caplog, change, topic_lock_id, reason
):
    with caplog.at_level(logging.WARNING):
        send({**LEGACY, **change}, topic_lock_id=topic_lock_id)
    assert table.items == {}
    assert reason in caplog.text


# 5. Keep same-time events
def test_different_events_at_same_time_are_both_stored(send, table):
    send(VALID)
    send({**VALID, "event": "door_opened"})
    assert {item["event"] for item in table.items.values()} == {
        "unlocked",
        "door_opened",
    }


# Plan decision: a storage failure must surface so Lambda retries
def test_storage_error_is_raised(send, table):
    table.error = RuntimeError("DynamoDB unavailable")
    with pytest.raises(RuntimeError):
        send(VALID)
