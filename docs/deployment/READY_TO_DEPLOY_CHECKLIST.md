# Remaining manual deployment steps

- [ ] Review and commit the source changes. Push only after approval.
- [ ] Create Cloudinary production product environment and private delivery permissions.
- [ ] Verify authenticated raw PDF support, upload/download/delete and SDK signed URL expiry.
- [ ] Inventory any historical S3 objects and plan a checksummed migration before storage cutover.
- [ ] Create persistent Railway MySQL database and restricted user. Configure backups and test restore.
- [ ] Create paid Render Key Value with persistence and noeviction.
- [ ] Deploy Render Blueprint. Set provider URLs, SMTP, public origins and secrets.
- [ ] Run Alembic and bootstrap administrator once.
- [ ] Configure Netlify same-origin API proxy with actual Render URL and verify cookies, CSRF and SSE.
- [ ] Build and deploy a Linux-isolated demo runtime with separate resources and credentials.
- [ ] Run live end-to-end flows, file access tests, backups, restore and monitoring checks.
- [ ] Publish live URLs only after deployment succeeds.
