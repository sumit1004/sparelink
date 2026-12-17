# Infrastructure and cost

Prices vary by region, use and tax. No purchase was made. Checked provider pricing pages on 2026-12-17.

**Minimum-cost functional public configuration:** Render API, worker and singleton Beat at 0.5 CPU/512 MB ($7/month each), persistent Render Key Value 256 MB ($10/month), Netlify static hosting ($0 on Free), and Railway MySQL on Hobby (a $5 monthly minimum with a $5 usage credit; a small light-use MySQL is estimated around $5/month). The rough total is about $36/month before traffic, usage, backups, optional domain, workspace upgrades, SMTP, Cloudinary or taxes. Render workspace subscription is $0 on Hobby; Render services total about $31/month. See [Render pricing](https://render.com/pricing), [Railway pricing](https://railway.com/pricing), and [Netlify pricing](https://www.netlify.com/pricing/).

**More reliable:** larger always-on API/worker, multiple API instances without local disks, paid persistent Key Value, managed MySQL with backups, custom domain, monitoring and alerting, tested recovery, separate production and demo accounts. Render's listed 1 CPU/2 GB plan is $25/month per service and 1 GB Key Value is $20/month; a single API, worker, Beat and 1 GB Key Value would be about $95/month, plus database and usage. Current demo cloud runtime is not prepared.

Render free web service sleeps after 15 idle minutes and takes about a minute to wake. Free Key Value has no data persistence. Persistent disks are paid and single-instance. Avoid free plans for Celery broker, Beat or MySQL. [Render FAQ](https://render.com/docs/faq) · [Persistent disks](https://render.com/docs/disks) · [Key Value persistence](https://render.com/docs/key-value).

Public configuration requires provider accounts, region selection, billing details, account credentials, domain, secret creation and real integration acceptance tests. These remain manual.
