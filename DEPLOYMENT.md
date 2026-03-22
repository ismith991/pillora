# Pillora Deployment Guide

Complete deployment guide for the Pillora Pharmacy AI system.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Local Development Setup](#local-development-setup)
3. [Supabase Setup](#supabase-setup)
4. [Twilio WhatsApp Setup](#twilio-whatsapp-setup)
5. [Bland.ai Setup](#blandai-setup)
6. [Database Migration](#database-migration)
7. [Testing with Seed Data](#testing-with-seed-data)
8. [Production Deployment](#production-deployment)
9. [Webhook Configuration](#webhook-configuration)
10. [Going Live Checklist](#going-live-checklist)

---

## Prerequisites

### Required Accounts
- [ ] Supabase Account (https://supabase.com)
- [ ] Twilio Account (https://twilio.com)
- [ ] Bland.ai Account (https://bland.ai)
- [ ] Railway Account (https://railway.app) - for production

### Required Tools
```bash
# Install Python 3.11+
python --version

# Install uv (package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## Local Development Setup

### 1. Clone and Setup

```bash
# Navigate to workspace
cd ~/.openclaw/workspace

# Create project directory
mkdir -p pillora
cd pillora

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Variables

Create `.env` file:

```env
# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-role-key

# Twilio
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_WHATSAPP_NUMBER=whatsapp:+977XXXXXXXXX

# Bland.ai
BLANDAI_API_KEY=your-bland-api-key

# OpenAI (for AI features)
OPENAI_API_KEY=sk-xxxxx

# Pharmacy Details
PHARMACY_NAME=Pillora
PHARMACY_PHONE=+977XXXXXXXXX
PHARMACIST_WHATSAPP=whatsapp:+977XXXXXXXXX
PHARMACIST_NAME=Pharmacist

# App Config
BASE_URL=http://localhost:8000
ENVIRONMENT=development
```

### 3. Run Locally

```bash
# Start the server
python main.py

# Or with uvicorn
uvicorn main:app --reload --port 8000
```

The app will be available at:
- Dashboard: http://localhost:8000/dashboard/
- Health: http://localhost:8000/health
- WhatsApp Webhook: http://localhost:8000/webhook/whatsapp

---

## Supabase Setup

### 1. Create Project

1. Go to https://supabase.com
2. Click "New Project"
3. Fill in details:
   - Name: `pillora-pharmacy`
   - Database Password: (save this!)
   - Region: `Asia (Singapore)` - closest to Nepal

### 2. Get Credentials

After project is created:

1. Go to **Settings → API**
2. Copy:
   - **Project URL** → `SUPABASE_URL`
   - **anon public** key → `SUPABASE_KEY`
   - **service_role** key → `SUPABASE_SERVICE_KEY` (keep secret!)

### 3. Enable UUID Extension

Run this in Supabase SQL Editor:
```sql
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

---

## Twilio WhatsApp Setup

### 1. Create Twilio Account

1. Go to https://twilio.com
2. Create account and verify phone number
3. Go to Console → Products → WhatsApp

### 2. Setup WhatsApp Sandbox

1. In Twilio Console, find WhatsApp
2. Enable WhatsApp Sandbox
3. Note your sandbox phone number (format: `whatsapp:+14155238871`)

### 3. Configure Webhook (for production)

In Twilio Console → WhatsApp → Sandbox Settings:
```
Sandbox callbacks URL: https://your-domain.com/webhook/whatsapp
```

### 4. Get Credentials

From Twilio Console:
- **Account SID** → `TWILIO_ACCOUNT_SID`
- **Auth Token** → `TWILIO_AUTH_TOKEN`
- **WhatsApp Number** → `TWILIO_WHATSAPP_NUMBER`

---

## Bland.ai Setup

### 1. Create Account

1. Go to https://bland.ai
2. Sign up and verify email

### 2. Get API Key

1. Go to Dashboard → API
2. Copy your API key → `BLANDAI_API_KEY`

### 3. Configure Phone Number (Optional)

1. In Bland.ai Dashboard, get a phone number
2. Configure webhook URL: `https://your-domain.com/webhook/voice/inbound`

---

## Database Migration

### 1. Run Migration

```bash
# Connect to Supabase and run the migration
psql -h your-db.supabase.co -U postgres -d postgres -f database/migrations/001_initial_schema.sql
```

Or use Supabase SQL Editor:
1. Copy contents of `database/migrations/001_initial_schema.sql`
2. Paste into SQL Editor
3. Run

### 2. Seed Test Data

```bash
# Run seed script
python -m database.seed
```

This creates:
- 5 doctors
- 30 medicines
- 10 patients
- 5 sample orders
- Conversation states

---

## Testing with Seed Data

### 1. Verify Data

In Supabase Table Editor, verify:
- [ ] `doctors` has 5 rows
- [ ] `medicines` has 30 rows
- [ ] `patients` has 10 rows

### 2. Test WhatsApp Flow

1. Send WhatsApp message to your Twilio sandbox number:
   ```
   Hello
   ```

2. Should receive welcome message

3. Try ordering:
   ```
   order paracetamol 10
   ```

4. Pharmacist should receive verification request

5. Reply from pharmacist:
   ```
   APPROVE [order-id]
   ```

### 3. Test Dashboard

1. Open http://localhost:8000/dashboard/
2. Should see:
   - Pending orders count
   - Low stock alerts
   - Today's appointments

---

## Production Deployment

### 1. Deploy to Railway

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Initialize project
railway init

# Add variables
railway variables set SUPABASE_URL=xxx
railway variables set SUPABASE_KEY=xxx
railway variables set SUPABASE_SERVICE_KEY=xxx
# ... add all other variables

# Deploy
railway up
```

### 2. Environment Variables in Railway

Set these in Railway Dashboard → Variables:
```
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_KEY=xxx
SUPABASE_SERVICE_KEY=xxx
TWILIO_ACCOUNT_SID=ACxxx
TWILIO_AUTH_TOKEN=xxx
TWILIO_WHATSAPP_NUMBER=whatsapp:+xxx
BLANDAI_API_KEY=xxx
OPENAI_API_KEY=sk-xxx
PHARMACY_NAME=Pillora
PHARMACY_PHONE=+977xxx
PHARMACIST_WHATSAPP=whatsapp:+977xxx
PHARMACIST_NAME=Pharmacist
BASE_URL=https://your-domain.com
ENVIRONMENT=production
```

### 3. Custom Domain (Optional)

In Railway → Settings → Domains:
- Add custom domain (e.g., `pillora.yourdomain.com`)

---

## Webhook Configuration

### Twilio WhatsApp Webhook

In Twilio Console:
1. Navigate to WhatsApp → Sandbox Settings
2. Set **When a message comes in**:
   ```
   https://your-domain.com/webhook/whatsapp
   ```

### Bland.ai Voice Webhook

In Bland.ai Dashboard:
1. Go to Voice → Inbound Settings
2. Set webhook URL:
   ```
   https://your-domain.com/webhook/voice/inbound
   ```

---

## Going Live Checklist

### Pre-Launch
- [ ] All environment variables configured
- [ ] Database migrated with schema
- [ ] Seed data loaded (or real data entered)
- [ ] Dashboard accessible at `/dashboard/`
- [ ] Health check returns OK

### WhatsApp Testing
- [ ] Patient can register via WhatsApp
- [ ] Patient can place order
- [ ] Pharmacist receives verification request
- [ ] Pharmacist can approve/reject
- [ ] Patient receives confirmation
- [ ] Delivery status updates work
- [ ] Adherence reminders are sent

### Voice Testing (Optional)
- [ ] Inbound calls work
- [ ] Menu options work
- [ ] Call escalations work

### Monitoring
- [ ] Check logs in Railway Dashboard
- [ ] Set up error alerts (optional)
- [ ] Monitor WhatsApp message delivery

### Launch
- [ ] Update Twilio to production (not sandbox)
- [ ] Announce to patients
- [ ] Provide WhatsApp number for orders

---

## Troubleshooting

### Common Issues

**"Connection refused" errors**
- Check if server is running
- Verify port 8000 is accessible

**WhatsApp messages not arriving**
- Verify webhook URL is correct
- Check Twilio console for errors
- Ensure phone number is in correct format

**Database errors**
- Check Supabase credentials
- Verify tables exist
- Check RLS policies

**Scheduler not running**
- Check logs for scheduler errors
- Verify timezone settings

### Logs Location

```bash
# View logs
tail -f pillora.log

# In Railway
railway logs
```

---

## Support

For issues or questions:
- Check logs first
- Review this guide
- Check Supabase/Twilio/Bland.ai status pages

---

*Last updated: March 2026*
*Version: 1.0.0*
