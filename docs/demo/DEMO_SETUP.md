# Running the local judge experience

Keep the normal Windows application running as described in the root README. The demo uses the existing Python 3.13 virtual environment, Node dependencies, the MySQL 8.0 server executable and Memurai Developer for local use. Its supervisor initializes an independent ephemeral database. It never asks for a MySQL or SMTP password.

1. Copy only the two VITE lines from [the example](../../.env.demo.example) to frontend/.env.local. The normal build hides links unless both settings are present and the current public origin matches. Restart Vite after editing the file.
2. From the repository root run the following in PowerShell.

```powershell
npm.cmd run build --prefix frontend
Set-Location backend
$env:DEMO_ENABLED='1'
.\.venv\Scripts\python.exe -u demo_server.py
```

3. Open [the normal landing page](http://localhost:5173) or [the private entry](http://127.0.0.1:8787/demo). Use separate browser contexts for separate evaluators. Tabs in one context share the owner cookie.
4. Choose Exit demo to destroy that evaluator's workspace. To close the service use Ctrl+C in its terminal or run `Set-Content backend/.demo-stop stop` from the project root. Shutdown discards all temporary workspaces. Rebuild after UI edits. Restart for gateway changes. Newly provisioned children import the current application.

## Configuration

DEMO_ENABLED must equal 1. DEMO_ORIGIN and DEMO_PUBLIC are exact origins. The local pair defaults to the addresses above. The gateway serves both the built UI and its relative API on `127.0.0.1:8787` locally (or `0.0.0.0:$PORT` on Render when hosted `https://` `DEMO_ORIGIN` and `DEMO_PUBLIC` are set). `GET`/`HEAD /healthz` checks gateway MySQL readiness. Use `npm.cmd run preview --prefix frontend` to verify built static bundles locally. The separate database uses loopback 13387. Each sandbox gets two free high ports. Avoid conflicting services. No new Windows service or firewall rule is needed.

DEMO_CAPACITY defaults to 3 with range 1–8. DEMO_SECONDS defaults to 3,600 with a maximum of 10,800. DEMO_IDLE defaults to 1,200 seconds of API inactivity, from 10 seconds through the absolute lifetime. DEMO_STARTS allows 10 starts per IP in 10 minutes with range 1–100. DEMO_RESETS allows three resets per five minutes with range 1–10. Reset keeps the absolute deadline. Status polling does not extend the lifetime. The countdown displays the earlier deadline.

The supervisor generates the DB credentials, signing material, private capability, storage path and Redis password. No provider credentials belong here. Remove the two VITE settings and rebuild to hide the entry. Stop the gateway to disable access. The regular API never mounts the control endpoints.

If startup fails, check port availability, the Vite build and the executable paths. After an abnormal OS shutdown, verify process ownership and the temporary path before removing any orphaned demo resources. Never clear the operational database or broker.
