# MySQL setup

Use MySQL 8.0 or 8.4. Keep the existing normalized schema and Alembic migrations. Railway requires a paid persistent database for a dependable public demo. Use a private network service URL and an application user restricted to the SpareLink database. Protect TLS in transit as supported by the provider.

Before initial launch provision database, least-privilege account, encrypted backup and restore procedure. Run `python -m alembic upgrade head` once. Create the first administrator using `python -m app.bootstrap` in an authenticated one-off shell. Never seed a production administrator default.

Back up before migrations, record current Alembic revision, test restore to a separate database and verify application reads. MySQL backups and recovery are provider account tasks not verified in this workspace.
