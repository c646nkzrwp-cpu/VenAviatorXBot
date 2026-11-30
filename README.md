# VenAviatorXBot

A Telegram bot for recording manually entered Aviator crash multipliers and reviewing simple historical statistics.

## Features
- `/add 1.45` records a multiplier
- `/stats` summarizes your recorded entries
- `/recent` lists the latest 10 entries
- `/risk` shows a responsible-play reminder
- `/undo` removes your latest entry

**Important:** This is a basic record-keeping and statistics starter. It does not connect to SportyBet, automatically collect rounds, or predict the next crash multiplier. Past results do not guarantee future outcomes.

## Environment variables
- `BOT_TOKEN` — your Telegram BotFather token (keep it secret)
- `WEBHOOK_SECRET` — optional secret for webhook verification
- `PORT` — supplied by many hosting platforms

## Run locally
```bash
pip install -r requirements.txt
export BOT_TOKEN="YOUR_TOKEN"
python main.py
```

For a hosted deployment, use a Python web service with `python main.py` as the start command, then configure Telegram's webhook to point to `https://YOUR-SERVICE/telegram-webhook`.

Do not commit your Telegram token to GitHub or send it in chat.
