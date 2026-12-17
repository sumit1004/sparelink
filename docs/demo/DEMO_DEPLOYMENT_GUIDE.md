# Hosting checklist

No external deployment has been made. The tested target is local Windows development. Use a dedicated, unprivileged Linux runtime for a hosted evaluation. Provide a supported MySQL 8 server executable named mysqld, an appropriately licensed Redis 7+ executable named redis-server, Python dependencies from backend/requirements.txt and the Vite production build. Verify the binaries against your staging image. Memurai Developer is for the local Windows setup only.

## Network and process boundaries

* Give the public application and demo different HTTPS hosts. Set VITE_PUBLIC_ORIGIN and VITE_DEMO_ORIGIN at frontend build time. Set DEMO_PUBLIC and DEMO_ORIGIN on the supervisor to the same corresponding origins with no path or trailing slash. The primary API remains independent. Do not proxy the demo API into the primary backend.
* Ship only the demo code and frontend/dist. Exclude native .env files, user data, object storage, logs, private keys, shell profiles and cloud credentials. Deny external egress from the demo. Use separate private networking from production and a writable, quota-limited ephemeral temporary directory. Reserve loopback 13387 and 8787 plus two ephemeral ports per active evaluator.
* Run one supervisor per isolated host or container. Route HTTPS only to 127.0.0.1:8787 on that host. Preserve the original Host and Origin. Overwrite X-Real-IP at the trusted edge. Disable buffering for /api/v1/events and allow long-lived streams. Apply body, connection, IP and request rate limits. Allow a cold startup timeout of at least 90 seconds. Never publish the child ports or database.
* Use a process manager that stops the entire group on crashes and removes temporary storage on recreation. No shared session registry exists. Scaling horizontally needs host affinity and separate volumes. Failover ends the sandbox. Do not share brokers between evaluators.

## Build and start

```sh
npm ci --prefix frontend
npm run build --prefix frontend
cd backend
python -m pip install -r requirements.txt
DEMO_ENABLED=1 python -u demo_server.py
```

Supply both origin pairs before their respective steps. See [configuration](DEMO_SETUP.md). No manual demo database credentials, bootstrap administrator, independent Beat or production migrations are required. Each new account receives its own schema migrated to head. The in-process Celery worker and fixed scheduler start with the application child. The gateway sweeps expired sessions every two seconds.

## Capacity and release gates

Start at one or two slots on a dedicated staging host and measure CPU, resident memory, MySQL storage and concurrent SSE connections before increasing the cap. Allocate the MySQL engine's working space, Python runtime and one application and Redis process per slot. The 64 MB Redis setting limits data memory only. The default three slots are a local evaluation choice. The [test report](DEMO_TEST_REPORT.md) is not a load certification.

Test both origins, production cookie rejection, CSP, TLS, streaming, capacity, shutdown and crash recovery behind the real proxy. Verify that the deployed environment cannot contact production or outside providers. Configure log redaction and monitoring. Roll back by disabling the public link, rebuilding the marketing frontend and stopping the isolated service. No operational schema rollback is needed.
