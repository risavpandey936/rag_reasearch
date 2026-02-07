# Render Deployment - Quick Checklist

## Before Deploying:
- [ ] Push code to GitHub
- [ ] Verify all files are committed (check .gitignore)
- [ ] Test locally one more time

## On Render:
- [ ] Create PostgreSQL database
- [ ] Copy Internal Database URL
- [ ] Create Web Service from GitHub repo
- [ ] Set environment variables:
  - [ ] SECRET_KEY
  - [ ] DATABASE_URL
  - [ ] GROQ_API_KEY
  - [ ] PYTHON_VERSION
- [ ] Deploy and monitor logs

## After Deployment:
- [ ] Test login/register
- [ ] Test PDF upload
- [ ] Test chat functionality
- [ ] Check for any errors in logs

## Environment Variables Template:
```
SECRET_KEY=<generate-with-secrets.token_hex(32)>
DATABASE_URL=<from-render-postgresql-internal-url>
GROQ_API_KEY=gsk_AZzp3lKbo2BvRFRJJT5RepVwyb3FYzFimSfIOG2jYR
PYTHON_VERSION=3.11.0
```

## Important Notes:
⚠️ Use INTERNAL database URL (not external)
⚠️ First deployment may take 5-10 minutes (downloading models)
⚠️ Free tier spins down after 15 min inactivity
⚠️ Uploaded files are temporary (ephemeral filesystem)
