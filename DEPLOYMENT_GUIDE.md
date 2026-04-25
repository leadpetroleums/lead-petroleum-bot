# Lead Petroleum AI Chatbot — Deployment Guide

## What you're deploying

A fully functional AI chatbot that:
- Answers questions about Lead Petroleum products using the official catalogue
- Runs entirely on free cloud hosting (Render.com)
- Uses Groq's free LLM API (no local installation needed)
- Embeds into your website as a simple iframe

**Total cost:** $0/month (free tier)

---

## Step 1: Get a Groq API Key (5 minutes)

The chatbot needs a Groq API key to generate responses. It's free.

1. Go to **https://console.groq.com**
2. Click **Sign Up** (use Google, GitHub, or email)
3. Once logged in, go to **API Keys** (left sidebar)
4. Click **Create API Key**
5. Copy the key (starts with `gsk_...`)
6. **Keep this safe** — you'll need it in Step 3

---

## Step 2: Deploy on Render.com (10 minutes)

Render is a free platform that hosts your chatbot 24/7.

### Option A: Deploy from GitHub (recommended)

If you have the project on GitHub:

1. Go to **https://render.com** and sign up (free account)
2. Click **New** → **Web Service**
3. Select **Build and deploy from a Git repository**
4. Connect your GitHub account and select the `lead-petroleum-bot` repository
5. Render will auto-detect the Dockerfile and `render.yaml`
6. Click **Create Web Service**
7. Go to **Environment** tab and add:
   - Key: `GROQ_API_KEY`
   - Value: (paste your API key from Step 1)
8. Click **Deploy**

Render will build and deploy in ~3–5 minutes. You'll see a URL like:
```
https://lead-petroleum-bot.onrender.com
```

### Option B: Deploy from a ZIP file (if no GitHub)

1. Go to **https://render.com** and sign up
2. Compress the entire `lead-petroleum-bot` folder as a ZIP
3. In Render dashboard, click **New** → **Web Service** → **Deploy an existing image**
4. Choose **Docker** and paste this command:
   ```
   docker build -t lead-petroleum-bot . && docker run -p 8000:8000 lead-petroleum-bot
   ```
5. Add the `GROQ_API_KEY` environment variable (see Option A, step 7)
6. Click **Create Web Service**

---

## Step 3: Test the bot is working (2 minutes)

Once Render says "Live", test the API:

1. Open your browser and go to: `https://your-bot-url.onrender.com/health`
   
   You should see: `{"status":"ok"}`

2. Try the chat endpoint:
   ```
   https://your-bot-url.onrender.com/api/chat?query=What%20oil%20for%20my%20diesel%20truck
   ```
   
   You should get a JSON response with the bot's answer.

If you see errors, check:
- GROQ_API_KEY is set correctly in Render environment
- Render deployment logs (in the Render dashboard)

---

## Step 4: Embed on your website (5 minutes)

Add the chatbot to any page on `leadpetroleum.com`:

1. Open the file `embed-widget.html` (in the project folder)
2. Replace `YOUR_BOT_URL` with your actual Render URL
   
   Example: if your Render app is `lead-petroleum-bot-xyz.onrender.com`, use:
   ```
   https://lead-petroleum-bot-xyz.onrender.com
   ```

3. Copy the entire `<style>` + `<div>` block from the file
4. Paste it into your website's HTML where you want the chatbot to appear
   
   Typically in `index.html` or your page template, in the `<body>` tag

5. Save and refresh your website — the chatbot should appear in an iframe

**To customize the appearance:**
- Change `height: 600px` to make it taller/shorter
- Change `max-width: 800px` to make it wider/narrower

---

## Step 5: Monitor and maintain

Render's free tier works great for low-traffic sites, but has one quirk:

**Apps sleep after 15 minutes of no traffic.** The first request after sleep takes ~30 seconds to wake up.

If this becomes an issue (buyers waiting too long), you can:
1. **Upgrade to Render's paid tier** (~$7/month for a standard instance)
2. **Use an uptime service** (UptimeRobot) to ping the bot every 10 minutes (keeps it awake)

For now, the free tier is fine for a petroleum product site (moderate traffic).

---

## Troubleshooting

### "Deployment failed" or "Build error"

1. Check Render logs (Dashboard → select service → Logs)
2. Common issues:
   - `GROQ_API_KEY` not set → go to Environment tab, add it
   - Wrong Python version → the Dockerfile uses Python 3.12, should be fine
3. If stuck, restart the deployment: click **Manual Deploy** → **Deploy latest commit**

### "Bot responds slowly (30+ seconds)"

This usually means:
1. The free-tier app just woke up from sleep (first request after 15 min idle)
2. Groq's free tier is rate-limited (30 requests/min)

Wait a moment and try again. Subsequent requests should be faster.

### "Chatbot appears but doesn't respond"

1. Check browser console (F12 → Console tab) for errors
2. Check Render app logs
3. Confirm GROQ_API_KEY is set in Render environment
4. Test the health endpoint manually (see Step 3)

---

## Going Live

Once everything is working:

1. **Tell your users** the chatbot is available on your website
2. **Monitor** the first week — check Render logs for errors
3. **Gather feedback** — the bot can always be improved

---

## Next steps / Upgrades

**Paid options if you want more features:**

- **Faster responses:** Upgrade Render to paid tier (~$7/month)
- **Higher query limits:** Use Groq's paid API (~$0.50/million tokens)
- **Customizations:** Add product filters, export results as PDF, etc.

For now, the free stack is production-ready. Good luck! 🚀

---

## Quick Reference

| What | Where |
|---|---|
| Groq API Key | https://console.groq.com |
| Render Deployment | https://render.com (dashboard) |
| Bot URL | `https://lead-petroleum-bot-xyz.onrender.com` |
| Health check | `https://your-bot-url/health` |
| Chat endpoint | `https://your-bot-url/api/chat?query=...` |
| Embed code | `embed-widget.html` (in project folder) |

