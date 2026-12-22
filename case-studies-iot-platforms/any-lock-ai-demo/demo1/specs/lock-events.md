# Lock events

Status: approved 2026-12-22

## Story

As the Any Lock backend, I store every event a lock sends, so owners can see the history.

## Message format

MQTT topic: `anylock/{lockId}/events`, one JSON object per message. Legacy locks (messages with `evt`) send `{"id":"LK-007","evt":"unlocked","t":1730714400}`. Current format:

```json
{"lockId":"LK-042","event":"unlocked","ts":"2026-11-04T10:00:00Z","battery":85}
```

| Field | Type | Rule | Legacy source |
|---|---|---|---|
| `lockId` | string | Required, not empty; not checked against the topic | The topic; `id` is ignored |
| `event` | string | Required, not empty; any value is accepted | `evt` |
| `ts` | string | Required, ISO 8601 in UTC ending in `Z`, set by the lock | `t`, Unix seconds, converted |
| `battery` | integer | Required, percent, 0 to 100 | None; stored without it |

## Acceptance criteria

1. **Store.** Given a valid message, current or legacy, when it arrives on the lock's topic, then one record with the fields above is stored.
2. **Keep history.** Given a lock with stored events, when an event with a new `ts` arrives, then it is added and earlier events are unchanged.
3. **Ignore duplicates.** Given a stored event, when the same message is delivered again, then there is still exactly one record for it.
4. **Reject invalid messages.** Given a JSON message that breaks a rule above, when it arrives, then nothing is stored and the reason is logged.
5. **Keep same-time events.** Given a stored event, when the same lock sends a different `event` with the same `ts`, then both are stored.

## Known limitations (demo only)

- A current-format lock can store events under another lock's ID, because a `lockId` in the message is not checked against the topic. Fix before production.
- Messages that are not valid JSON are not stored, and the Lambda does not log them.

## Out of scope

API or UI for reading the history, alerts (such as low battery), commands to locks, lock provisioning and certificates, data retention and deletion.
