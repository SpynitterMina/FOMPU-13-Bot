# 🏥 Med School Telegram Bot — Full Setup Guide

## What You Get
A Telegram bot with this menu flow:
`Year → Term → Block → Subject → Lecture → 📄 PDF + 🎬 Video sent to you`

---

## Step 1: Install Python (one time only)
1. Go to https://python.org/downloads
2. Download Python 3.11 or newer
3. Install it — on Windows, **check "Add to PATH"** during install

---

## Step 2: Get Your Files Ready
1. Open this folder on your computer
2. Open a terminal (Command Prompt on Windows, Terminal on Mac/Linux)
3. Navigate to this folder:
   ```
   cd path/to/med_bot
   ```
4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

---

## Step 3: Get File IDs from Telegram

### A. Put your token in the helper script
- Open `get_file_ids.py`
- Replace `YOUR_TOKEN_HERE` with your BotFather token

### B. Run the helper
```
python get_file_ids.py
```

### C. Forward files to your bot
- Open Telegram
- Go to your group with the lecture files
- Forward each PDF and video to **your bot** (the one you created)
- The terminal will print the `file_id` — copy each one

---

## Step 4: Fill in library.json

Open `library.json` and follow this structure exactly:

```json
{
  "Year 1": {
    "Term 1": {
      "Block Name": {
        "Subject Name": {
          "Lecture Name": {
            "pdf": "PASTE_PDF_FILE_ID_HERE",
            "videos": ["PASTE_VIDEO_FILE_ID_HERE"]
          }
        }
      }
    }
  }
}
```

**Tips:**
- If a lecture has no PDF, use `"pdf": ""`
- If a lecture has no video, use `"videos": []`
- If a lecture has 2 video parts: `"videos": ["id1", "id2"]`
- Names can be anything — they appear as buttons in the bot

---

## Step 5: Run the Bot Locally (Test)

```
python bot.py
```

Open Telegram, find your bot, send `/start` — it should work!

---

## Step 6: Keep It Running 24/7 for Free (Railway)

1. Go to https://github.com and create a free account
2. Create a new repository, upload all 4 files:
   - `bot.py`
   - `library.json`
   - `requirements.txt`
   - `Procfile`
3. Go to https://railway.app
4. Sign in with GitHub
5. Click **New Project → Deploy from GitHub repo**
6. Select your repository
7. Go to **Variables** tab → Add:
   - Name: `BOT_TOKEN`
   - Value: your token from BotFather
8. Click **Deploy** — done! Bot runs 24/7 for free.

---

## Adding More Lectures Later

1. Get the file_id using `get_file_ids.py`
2. Add it to `library.json`
3. Push to GitHub — Railway auto-redeploys

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| Bot doesn't respond | Check your token is correct |
| File not sending | Double-check the file_id — they're long strings |
| `JSONDecodeError` | Validate your library.json at https://jsonlint.com |
