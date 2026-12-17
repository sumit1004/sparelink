# Security checklist

- [x] Production configuration requires HTTPS origins, MySQL password and Cloudinary credentials.
- [x] Production rejects local or S3 primary storage selection.
- [x] Upload content signature and existing organization authorization checks retained.
- [x] Private files are streamed through authenticated endpoint; provider URL is not returned.
- [ ] Validate signed download SDK parameters against a real Cloudinary account.
- [ ] Confirm account supports authenticated raw PDF delivery.
- [ ] Configure secret storage, key rotation and TLS database/broker URLs.
- [ ] Validate Netlify proxy cookie, CORS, CSRF, SSE and uploads.
- [ ] Review trusted proxy IP behavior and rate limits.
- [ ] Deploy separate isolated cloud demo runtime.
- [ ] Run malware scanning and public abuse/load checks before public opening.

Local audit is not a penetration test.
