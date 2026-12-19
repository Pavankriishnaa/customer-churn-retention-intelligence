# Stage 3 | Private demonstration plan

**Status: planning only.** No resources have been requested. This is an option for the existing two-service Compose stack. Public serving requires separate controls. The original [local and Docker guide](deployment.md) covers setup.

## Before approval

1. Review the [audit](../FINAL_PROJECT_AUDIT.md) and [package evidence](../reports/stage3_scan.csv). Resolve remaining High findings or record a scoped risk decision for a time-limited private demonstration. Repeat the scan with a current database on the exact deployment image. Do not deploy with unresolved Critical findings.
2. Choose an existing private Linux host or a new provider and region. One option is a single x86-64 Ubuntu EC2 instance with encrypted storage. Use the IBM sample only. Confirm the allowed audience, duration, permitted cost and cleanup date. No credentials belong in chat, Git, the image or the dashboard.
3. Produce an estimate for the chosen host, storage, addresses, outbound traffic, networking, logs and snapshots. Confirm access and budget with the account owner. Obtain explicit approval before provisioning. A budget notification alone cannot enforce a spending cap.

## Only after explicit approval

4. Use an existing managed network where possible. For AWS, configure a least-privilege instance role, Systems Manager Agent and outbound connectivity for management and required downloads. Keep all inbound ports closed. Restrict session access to named operators. See [Session Manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html).
5. Use the reviewed source revision containing the security changes. Verify the Dockerfile digest and build for Linux amd64. Follow the Linux dependency setup in the deployment guide, run data preparation, business analytics, MLflow reconstruction, staging and pytest. Use a fresh release directory. Restrict the data and trusted artifact mount permissions to required users. Do not transfer local secrets or tracking databases.
6. Start Compose on loopback, check health, then run the following from the checkout with its Python environment active.

~~~bash
python -m scripts.docker_replay
docker compose exec -T dashboard python - < scripts/docker_dashboard.py
docker compose ps
~~~

7. With the AWS CLI and Session Manager plugin configured locally, use [port forwarding](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html) to reach the dashboard. Replace the placeholders only after approval. This example uses PowerShell and avoids the native local dashboard port.

~~~powershell
aws ssm start-session --region REGION --target INSTANCE_ID --document-name AWS-StartPortForwardingSession --parameters "portNumber=8501,localPortNumber=18501"
~~~

Open [the forwarded dashboard](http://127.0.0.1:18501). Check an individual explanation, a batch and a report download. Keep API access internal. Verify that the remote ports are unreachable directly. Record release identity, test results, resource use and sanitized application errors. Session Manager does not log forwarded session contents.

8. On failure, stop the stack. Restore only a previously reviewed image and matching verified release or keep the service offline. End the tunnel and run Docker Compose teardown. Terminate newly approved resources on schedule, check remaining disks, snapshots, addresses and network resources, and verify billing. Preserve any pre-existing infrastructure.
