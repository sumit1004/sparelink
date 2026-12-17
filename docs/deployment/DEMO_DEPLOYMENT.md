# Demo cloud status

The tested demo supervisor is local Windows-specific: it launches local mysqld and Memurai processes, allocates schemas on fixed ports and supervises child processes in-process. It must not be deployed as-is to Render. The demo isolation implementation is suitable for local judge testing only.

A cloud demo needs a separately designed Linux orchestrator, per-judge database isolation, process/container lifecycle supervision, per-session Redis queues, storage and signing secrets, quotas and cleanup. Deploy on separate accounts or isolated private services with no production secrets or database access. Use different Cloudinary product environment and separate Render key value. Current production Blueprint does not provision a demo service. Do not publish the localhost demo URL.
