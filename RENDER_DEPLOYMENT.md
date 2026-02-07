# Render Deployment Guide for RAG Research Bot

## Pre-Deployment Checklist ✅

### Files Ready:
- ✅ `Procfile` - Configured with gunicorn
- ✅ `requirements.txt` - All dependencies listed
- ✅ `runtime.txt` - Python 3.11 specified
- ✅ `.gitignore` - Sensitive files excluded
- ✅ `app.py` - Database config updated for PostgreSQL

---

## Step-by-Step Deployment Instructions

### 1. **Push Code to GitHub**
```bash
git add .
git commit -m "Prepare for Render deployment"
git push origin main
```

### 2. **Create Render Account**
- Go to [render.com](https://render.com)
- Sign up or log in with GitHub

### 3. **Create PostgreSQL Database**
1. Click **"New +"** → **"PostgreSQL"**
2. Configure:
   - **Name**: `rag-research-db`
   - **Database**: `rag_research`
   - **User**: (auto-generated)
   - **Region**: Choose closest to you
   - **Plan**: Free tier
3. Click **"Create Database"**
4. **IMPORTANT**: Copy the **Internal Database URL** (starts with `postgres://`)

### 4. **Create Web Service**
1. Click **"New +"** → **"Web Service"**
2. Connect your GitHub repository
3. Configure:
   - **Name**: `rag-research-bot`
   - **Region**: Same as database
   - **Branch**: `main`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app` (auto-detected from Procfile)
   - **Plan**: Free tier

### 5. **Set Environment Variables**
In the Render dashboard, go to **Environment** tab and add:

| Key | Value | Notes |
|-----|-------|-------|
| `SECRET_KEY` | `your-secret-key-here` | Generate a random string |
| `DATABASE_URL` | `postgres://...` | Paste Internal Database URL from step 3 |
| `GROQ_API_KEY` | `gsk_...` | Your Groq API key |
| `PYTHON_VERSION` | `3.11.0` | Match runtime.txt |

**To generate a SECRET_KEY:**
```python
import secrets
print(secrets.token_hex(32))
```

### 6. **Deploy**
1. Click **"Create Web Service"**
2. Render will automatically:
   - Install dependencies
   - Start the application
   - Assign a URL (e.g., `https://rag-research-bot.onrender.com`)

---

## ⚠️ Known Issues & Solutions

### Issue 1: **Build Timeout (sentence-transformers)**
**Problem**: First deployment may timeout downloading AI models (~500MB)

**Solutions**:
- **Option A**: Increase build timeout in Render settings (paid plans)
- **Option B**: Use a smaller model:
  ```python
  # In app.py, line 40
  embed_model = SentenceTransformer("all-MiniLM-L6-v2")  # Current
  # Change to:
  embed_model = SentenceTransformer("paraphrase-MiniLM-L3-v2")  # Smaller, faster
  ```

### Issue 2: **Ephemeral Filesystem**
**Problem**: Uploaded PDFs will be deleted on each deployment

**Solutions**:
- **Option A**: Use cloud storage (AWS S3, Cloudinary)
- **Option B**: Store PDFs in PostgreSQL as BLOB (not recommended for large files)
- **Option C**: Accept temporary storage (files persist during runtime, deleted on redeploy)

### Issue 3: **Free Tier Limitations**
- **Spin down after 15 min inactivity** → First request after inactivity takes ~30 seconds
- **750 hours/month** → Enough for testing, not 24/7 production
- **No persistent disk** → Use database or cloud storage

---

## Post-Deployment Testing

### 1. **Check Health**
Visit: `https://your-app.onrender.com/login`

### 2. **Test Registration**
1. Register a new account
2. Verify redirect to profile page

### 3. **Test PDF Upload**
1. Upload a PDF
2. Check logs for processing confirmation

### 4. **Test Chat**
1. Ask a question about the uploaded PDF
2. Verify AI response

---

## Monitoring & Logs

### View Logs:
1. Go to Render dashboard
2. Click on your web service
3. Click **"Logs"** tab
4. Monitor for errors

### Common Log Messages:
- ✅ `AI Models initialized successfully.` - Good!
- ✅ `Database initialized.` - Good!
- ❌ `CRITICAL ERROR initializing models` - Check GROQ_API_KEY
- ❌ `Database connection failed` - Check DATABASE_URL

---

## Troubleshooting

### App Won't Start:
1. Check logs for error messages
2. Verify all environment variables are set
3. Ensure DATABASE_URL is the **Internal** URL (not External)

### Database Errors:
1. Verify PostgreSQL database is running
2. Check DATABASE_URL format: `postgresql://user:pass@host/db`
3. Ensure database is in same region as web service

### API Errors:
1. Verify GROQ_API_KEY is correct
2. Check Groq API quota/limits
3. Test API key locally first

---

## Upgrading to Paid Plan (Optional)

### Benefits:
- No spin-down (always-on)
- Persistent disk storage
- Longer build timeouts
- More RAM/CPU
- Custom domains

### Cost:
- **Starter**: $7/month (web service)
- **PostgreSQL**: $7/month (database)
- **Total**: ~$14/month

---

## Alternative: Use SQLite (Not Recommended)

If you want to test without PostgreSQL:

1. **Don't create PostgreSQL database**
2. **Don't set DATABASE_URL** (will use SQLite)
3. **Warning**: Database will reset on every deployment!

---

## Next Steps After Deployment

1. **Custom Domain** (paid plans only)
2. **HTTPS** (automatic on Render)
3. **CI/CD** (auto-deploy on git push)
4. **Monitoring** (Render provides basic metrics)
5. **Backups** (PostgreSQL auto-backups on paid plans)

---

## Support Resources

- **Render Docs**: https://render.com/docs
- **Render Community**: https://community.render.com
- **Flask Deployment**: https://flask.palletsprojects.com/en/latest/deploying/

---

## Summary

✅ **Ready to Deploy**: Yes, with the fixes applied
⚠️ **Watch Out For**: Model download timeout, ephemeral storage
💡 **Recommendation**: Start with free tier, upgrade if needed

Good luck with your deployment! 🚀
