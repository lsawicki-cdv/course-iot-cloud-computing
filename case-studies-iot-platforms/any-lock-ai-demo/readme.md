# Any Lock AI Demo – Step-by-Step Prompts

## How to run it

The demo has 10 steps, each 3–5 minutes, about 45 minutes in total. Paste one prompt, let Claude Code work, then pause before the next step. The pause is the lesson: students judge what the agent did and say what they would have checked by hand.

What gets built: the Any Lock event pipeline on AWS. A lock publishes to an AWS IoT Core topic, an IoT rule calls a Python Lambda, and the Lambda saves the event to DynamoDB. CloudWatch watches it. Everything is in Terraform, as in the labs.

| # | Step | Time (min) | Lecture topic it shows |
| --- | --- | --- | --- |
| 0 | Show the setup and guardrails | 3 | Claude Code, CLAUDE.md, permissions |
| 1 | Explore the sandbox account | 3 | MCP server, read-only role |
| 2 | Write the spec | 5 | Spec-driven development: WHAT and WHY |
| 3 | Plan and tasks | 4 | Plan mode, human review |
| 4 | Test first, then the handler | 5 | Feedback loop: tests |
| 5 | Terraform plan | 5 | IaC, reviewing a plan |
| 6 | Deploy and send a lock event | 4 | Feedback loop: real system |
| 7 | Break it: a bad firmware message | 5 | Logs, Logs Insights |
| 8 | Fix it, test first | 4 | Regression test |
| 9 | Alarm and cost | 4 | CloudWatch alarm, budget |
| 10 | Clean up and discuss | 3 | terraform destroy, basics first |

Rules that keep it short:

- Each prompt ends with a stop instruction, so the agent never runs ahead into the next step.
- Before class, run the whole demo once and tag the repo after each step (`git tag step-4`). If a step stalls for more than 2 minutes, run `git checkout step-N` and go on.
- Keep the terminal font large and turn off auto-accept. Every permission prompt is something to point at.

## Example result

`demo1/` is the result of one run of these prompts, up to step 9. Use it as a fallback, or compare it with your own run: the same prompts can give a different spec, validation rules and tests.

```bash
cd demo1
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

## Before class

The agent stays read-only for the whole demo. It edits local files and reads AWS through the MCP server. You run `terraform apply` and the test publish yourself, in a second terminal with a write profile. That split is the guardrail students should remember.

- [ ] Sandbox AWS account with a budget alert (for example 10 USD: the AWS resources cost only cents)
- [ ] Claude Code installed and signed in with your Claude account (Pro or Max plan, or a Claude Console account with API credits). Keep the default model. Claude Code usage is billed to that account, not to AWS.
- [ ] Profile `anylock-readonly`: `ReadOnlyAccess` only, used by Claude Code and the MCP server in terminal 1
- [ ] Profile `anylock-deployer`: write access in the sandbox only, used in terminal 2
- [ ] AWS MCP Server added at local scope in the repo, signing as `anylock-readonly` (`claude mcp add-json -s local aws-mcp ...` with the MCP Proxy for AWS and `--profile anylock-readonly`). Check that `claude mcp get aws-mcp` inside the repo shows *Local config*: the user-scope entry may use a write profile
- [ ] Empty Git repo `anylock-demo` with the `CLAUDE.md` below, Python 3.12, pytest, Terraform
- [ ] One full dry run, with `git tag step-N` after each step

Sign in once before class, in either terminal: `aws login --profile cdv`. Both profiles assume their role on top of this login.

Terminal 1 (the agent):

```bash
export AWS_PROFILE=anylock-readonly AWS_REGION=eu-north-1
eval "$(aws configure export-credentials --profile anylock-readonly --format env)"
cd anylock-demo && claude
```

Terminal 2 (you):

```bash
unset AWS_PROFILE
eval "$(aws configure export-credentials --profile anylock-deployer --format env)"
export AWS_REGION=eu-north-1
```

Terraform cannot read `aws login` sessions, so the `eval` line has the CLI export the role credentials as environment variables. They expire after about 1 hour: on `ExpiredToken`, run the `eval` line again (in terminal 1, exit Claude Code first, then start it again). If that fails too, run `aws login --profile cdv` first.

`CLAUDE.md` in the repo root:

```markdown
# Any Lock demo
- Stack: AWS IoT Core rule -> Lambda (Python 3.12) -> DynamoDB. IaC: Terraform in infra/.
- Region eu-north-1. All resource names start with anylock-demo-.
- Specs live in specs/. Do not write code before the spec and the plan are approved.
- Tests: pytest in tests/. Write a failing test before every change.
- You may NOT run terraform apply/destroy or any AWS write operation. Propose; the human runs it.
- Keep changes small. Stop and wait after each task.
```

## The steps

Each step: the prompt to paste in terminal 1 and what to point at while it runs.

### Step 0 · Setup and guardrails (3 min)

Type `/status` (signed-in account and model), `/mcp` (aws-mcp connected) and `/permissions`. Then paste:

```text
Read CLAUDE.md. In 3 short bullets, tell me what you are NOT allowed to do in this project. Then stop.
```

- Point out: the model runs at Anthropic, not in AWS. Prompts and the code it reads leave your machine, so ask what that means for company code. The agent reaches AWS only through the MCP server and the read-only profile.

### Step 1 · Explore the sandbox (3 min)

```text
Use the AWS MCP server, read-only. Region eu-north-1.
1. Which AWS identity are you using?
2. List IoT topic rules, Lambda functions and DynamoDB tables whose names start with anylock-demo-.
Answer in one short table. Do not create anything. Stop.
```

- Point out: the permission prompt for each `aws___run_script` (a short Python script that calls the AWS API), and that the identity is the read-only role. The list is empty, and that is fine.

### Step 2 · Write the spec (5 min)

```text
Draft specs/lock-events.md for this feature. Keep it under 40 lines.
Story: as the Any Lock backend I store every event a lock sends, so owners can see the history.
Input: MQTT topic anylock/{lockId}/events, JSON like
{"lockId":"LK-042","event":"unlocked","ts":"2026-11-04T10:00:00Z","battery":85}
Sections: story, message format, max 5 acceptance criteria (Given/When/Then), out of scope.
Write only the spec. No code. Stop.
```

Then edit the spec yourself, in front of the class. For example, add: “events expire after 90 days (DynamoDB TTL)”.

- Point out: steps 1–3 of spec-driven development belong to the engineer. The agent drafts and you decide.

### Step 3 · Plan and tasks (4 min)

Switch to plan mode (Shift+Tab), then:

```text
Read specs/lock-events.md. Propose a plan:
- the Lambda event is the message JSON exactly as published (IoT rule SELECT *)
- files you will create (src/, tests/, infra/)
- DynamoDB key design
- the exact IAM permissions the Lambda needs
- a numbered task list, max 6 tasks
Do not write any code yet.
```

Approve the plan only after checking two things aloud: the key (`pk = lockId`, `sk = ts`) and least privilege (`dynamodb:PutItem` on one table plus CloudWatch Logs, nothing with `*`).

- Point out: a wrong key or a `dynamodb:*` permission is easy to catch here and expensive later.

### Step 4 · Test first, then the handler (5 min)

```text
Do tasks for the Lambda handler only. The event is the raw message dict.
1. Write tests/test_handler.py from the acceptance criteria. Mock the DynamoDB table, no AWS calls.
2. Run pytest and show me that it fails.
3. Write src/handler.py until all tests pass. Run pytest again.
Stop after the tests are green.
```

- Point out: red, then green. The test is the feedback loop that lets the agent check itself.

### Step 5 · Terraform plan (5 min)

```text
Create the Terraform code in infra/ from the approved plan:
- DynamoDB table anylock-demo-events, on-demand, TTL attribute expiresAt
- Lambda from src/ (Python 3.12) with its own IAM role, least privilege
- IoT topic rule: SELECT * FROM 'anylock/+/events', action = the Lambda, plus the Lambda permission for IoT
Run terraform fmt, init, validate and plan.
Summarize the plan: how many resources, and every IAM action it grants.
Do NOT apply. Stop.
```

- Point out: `plan` works with the read-only role, and `apply` would not. Read the IAM summary with the class.

### Step 6 · Deploy and send a lock event (4 min)

In terminal 2 (you), apply and then publish one message:

```bash
terraform -chdir=infra apply
EP=$(aws iot describe-endpoint --endpoint-type iot:Data-ATS --query endpointAddress --output text)
aws iot-data publish --endpoint-url https://$EP --topic anylock/LK-042/events \
  --cli-binary-format raw-in-base64-out \
  --payload '{"lockId":"LK-042","event":"unlocked","ts":"2026-11-04T10:00:00Z","battery":85}'
```

Then, in terminal 1:

```text
Read-only check: is there an item for LK-042 in anylock-demo-events?
Show the last 5 log lines of the Lambda. Stop.
```

- Point out: this is the real feedback loop. Unit tests passed, and now the whole path works in the cloud.

### Step 7 · Break it: a bad firmware message (5 min)

In terminal 2, publish a message from “old firmware” with different field names and an epoch timestamp:

```bash
aws iot-data publish --endpoint-url https://$EP --topic anylock/LK-007/events \
  --cli-binary-format raw-in-base64-out \
  --payload '{"id":"LK-007","evt":"unlocked","t":1730714400}'
```

Then, in terminal 1, describe it like a support ticket:

```text
Support ticket: the owner of lock LK-007 says it unlocked a minute ago, but the app shows nothing.
Investigate read-only: Lambda metrics (Errors) and a CloudWatch Logs Insights query.
Show me the query you ran. Give the root cause in 3 sentences. Do not change any code. Stop.
```

- Point out: the Logs Insights query is something students must be able to write themselves. If the Lambda crashed, Errors may show 3, because asynchronous invocations are retried twice. If the handler rejected the message quietly, the data is still lost.

### Step 8 · Fix it, test first (4 min)

```text
Fix the LK-007 problem in this order:
1. Add the legacy message format to specs/lock-events.md (lockId may come only from the topic).
2. Add a failing test with the exact LK-007 message. Run pytest, show red.
3. Fix the handler (and the IoT rule SQL if needed, e.g. topic(2) AS topicLockId). Run pytest, show green.
4. Run terraform plan and summarize the change. Do NOT apply. Stop.
```

Apply in terminal 2, publish the LK-007 message again and ask the agent to confirm that the item exists.

- Point out: spec, then test, then code. The bug is now a regression test and will not come back unnoticed.

### Step 9 · Alarm and cost (4 min)

```text
1. Add to infra/: an SNS topic with my email as a variable, and a CloudWatch alarm
   when the Lambda Errors sum >= 1 in 5 minutes. Run terraform plan, do not apply.
2. Using current AWS pricing pages, estimate the monthly cost for 10,000 locks
   sending 20 events per day each (IoT Core messages + rule actions, Lambda, DynamoDB writes).
   Show the arithmetic and the source pages. Stop.
```

- Point out: check the arithmetic together (10,000 × 20 × 30 = 6 million events a month). Agents make arithmetic and pricing mistakes too.

### Step 10 · Clean up and discuss (3 min)

In terminal 2:

```bash
terraform -chdir=infra destroy
```

Then, in terminal 1:

```text
Read-only: list every resource in eu-north-1 whose name starts with anylock-demo-. Confirm that nothing is left. Stop.
```

## If time runs short

- Short of time: skip step 1 and the cost part of step 9 (saves about 5 minutes).
- Agent stalls or goes off track: press Esc, run `git checkout step-N`, and continue from the next step.
- A usage limit or an MCP error: show the tagged result and explain the error. That is a real-world lesson too.
- Always run step 10, even if you skip others. Nothing should be left running in the sandbox.
