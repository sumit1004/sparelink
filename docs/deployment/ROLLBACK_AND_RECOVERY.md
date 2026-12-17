# Rollback and recovery

Application: redeploy prior immutable image and compatible source revision. Do not roll back schema blindly. Back up database and record migration head first. Alembic downgrade is allowed only after review of that migration's data effects. Current 003 migration adds nullable metadata and defaults; restore from backup for failed migration.

Database: stop writes, create snapshot, restore to a separate MySQL instance, validate row counts and application smoke checks, then update restricted connection values and redeploy. Keep original database untouched until validation.

Broker: use persistent Key Value. Inspect queued MySQL jobs before replay. Avoid global flush and duplicate SMTP delivery. Beat must be singleton.

Files: retain original local/S3 sources during staged migration. Cloudinary cleanup requires confirmed IDs and a verified backup. Do not mass delete assets to recover space.

Restart API, worker and singleton Beat separately. Check /api/v1/health, task heartbeats, SMTP test message and private file download.
