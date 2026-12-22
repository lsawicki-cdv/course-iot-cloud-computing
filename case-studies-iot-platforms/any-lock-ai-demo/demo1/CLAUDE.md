# Any Lock demo
- Stack: AWS IoT Core rule -> Lambda (Python 3.12) -> DynamoDB. IaC: Terraform in infra/.
- Region eu-north-1. All resource names start with anylock-demo-.
- Specs live in specs/. Do not write code before the spec and the plan are approved.
- Tests: pytest in tests/. Write a failing test before every change.
- You may NOT run terraform apply/destroy or any AWS write operation. Propose; the human runs it.
- Keep changes small. Stop and wait after each task.
