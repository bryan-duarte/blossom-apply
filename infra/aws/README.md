# CloudWatch logs and metrics on ECS

The API and the worker write JSON log lines and CloudWatch Embedded Metric Format (EMF) lines to stdout. The app has no AWS logging code. The `awslogs` driver of the ECS task sends stdout to CloudWatch Logs. CloudWatch Logs reads each EMF line and makes the metrics in the `blossom-refunds` namespace. There are no metric filters and no CloudWatch agent.

| File | What it holds |
|---|---|
| `log-groups.json` | The two log groups, their retention (30 days) and their tag. |
| `api-task-definition.json` | The Fargate task of the API (`blossom-api`), with the `awslogs` driver. |
| `mcp-task-definition.json` | The Fargate task of the analyst MCP server (`blossom-mcp`), with the `awslogs` driver. It reads the same database URLs and keys as the API, plus `MCP_STAFF_TOKENS` and `MCP_REQUEST_STATE_KEY`. |
| `worker-task-definition.json` | The Fargate task of the refund worker (`blossom-worker`), with the `awslogs` driver. It reads only the two `refund_worker` database URLs. |

## Before you apply

1. Replace each placeholder: `<ACCOUNT_ID>`, `<REGION>`, `<API_IMAGE_URI>`, `<WORKER_IMAGE_URI>`, `<CORE_BANKING_URL>` and `<ALB_SUBNET_CIDRS>`. `FORWARDED_ALLOW_IPS` lists the subnets of your load balancer, comma separated: uvicorn reads `X-Forwarded-For` only from them, so the rate limits see the real client address.
2. Make the `blossom-*` secrets in Secrets Manager. The API task reads `DEMO_EMAIL`, `DEMO_PASSWORD` (16 or more characters), `SESSION_SECRET` (32 or more random characters), `ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY` and the database URLs from them. The worker reads only `WORKER_CORE_DATABASE_URL` and `WORKER_OPS_DATABASE_URL`, which log in as `refund_worker`. The API does not start without the demo email, password and session secret. Do not put a secret value in these files.
3. Make the three IAM roles, `blossom-ecs-execution`, `blossom-ecs-task` (API) and `blossom-ecs-worker-task` (worker, no AWS permissions needed). Tag them `project=blossom`.

The execution role needs these permissions:

- `logs:CreateLogStream` and `logs:PutLogEvents` on `blossom-api` and `blossom-worker`.
- `secretsmanager:GetSecretValue` on `arn:aws:secretsmanager:<REGION>:<ACCOUNT_ID>:secret:blossom-*`.
- The usual image pull permissions (`ecr:GetAuthorizationToken`, `ecr:BatchGetImage`, `ecr:GetDownloadUrlForLayer`).

Database connections: each API task opens at most 33 (two app pools of 5+5, two agent pools of 2+2, 4 for checkpoints and one LISTEN connection), and each worker task at most 8. Make sure the sum over all tasks stays under `max_connections` of the database class, or put RDS Proxy in front. `APP_POOL`, `AGENT_POOL` (JSON such as `{"size": 5, "overflow": 5}`) and `DB_CHECKPOINT_POOL_MAX` change the sizes.

Also cap the request body at the load balancer or WAF (for example a WAF size constraint of 3 MB on the body). The API refuses bodies over 256 KB, and document uploads over about 2 MB, but a cap in front stops a large upload before it reaches a task.

## Apply

Run the commands from the repository root, in this order.

```bash
aws logs create-log-group --log-group-name blossom-api --tags project=blossom --region <REGION>
aws logs put-retention-policy --log-group-name blossom-api --retention-in-days 30 --region <REGION>
aws logs create-log-group --log-group-name blossom-worker --tags project=blossom --region <REGION>
aws logs put-retention-policy --log-group-name blossom-worker --retention-in-days 30 --region <REGION>
aws logs create-log-group --log-group-name blossom-mcp --tags project=blossom --region <REGION>
aws logs put-retention-policy --log-group-name blossom-mcp --retention-in-days 30 --region <REGION>
aws ecs register-task-definition --cli-input-json file://infra/aws/api-task-definition.json --region <REGION>
aws ecs register-task-definition --cli-input-json file://infra/aws/worker-task-definition.json --region <REGION>
aws ecs register-task-definition --cli-input-json file://infra/aws/mcp-task-definition.json --region <REGION>
```

`create-log-group` sets the tag when it makes the group. To tag a group that already exists, use `aws logs tag-resource --resource-arn arn:aws:logs:<REGION>:<ACCOUNT_ID>:log-group:blossom-api --tags project=blossom`.

## What you find in CloudWatch

Each JSON log line carries `request_id`, and the lines of an agent run also carry `run_id` and `case_id`. The API sends `X-Request-ID` back on each response, so a support ticket can point to the log lines of one request.

| EMF event | Dimensions | Metrics |
|---|---|---|
| `api_request` | `route`, `method`, `status_class` | `latency_ms`, `requests` |
| `model_call` | `model`, `step` | `latency_ms`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `cost_micro_usd`, `fallback_calls` |
| `tool_call` | `tool`, `status` | `latency_ms`, `calls` |
| `run_outcome` | `kind`, `status`, `reason` | `runs` |

The ids are properties of the EMF line, not dimensions. A dimension with one value for each request makes one metric for each request, and CloudWatch bills each metric.
