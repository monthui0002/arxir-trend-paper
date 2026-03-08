# arxir-trend-paper

Telegram bot that discovers, ranks, and summarizes arXiv research papers for developers.

## Features

- Fetches arXiv papers by category using `arxiv`
- Supports ranking modes: `latest`, `impact`, `popularity`, `hybrid`
- Summarizes papers with OpenAI API (fallback summary if unavailable)
- Telegram command `/papers <category> <ranking> [top_n]`
- Inline keyboard menu (`/menu`) for category + ranking selection
- Optional daily scheduled reports to a Telegram chat/channel
- Caching with Redis (optional) or in-memory fallback
- Type hints, logging, modular service-oriented design

## Project structure

```text
project-root/
  bot/
    commands.py
    telegram_bot.py
  services/
    arxiv_service.py
    ranking_service.py
    summarizer_service.py
    cache_service.py
  models/
    paper.py
  scheduler/
    scheduler.py
  config/
    settings.py
  main.py
  requirements.txt
  .env.example
  README.md
```

## Requirements

- Python 3.11+
- Telegram bot token
- OpenAI API key (optional, but recommended for real summaries)
- Redis (optional)

## Installation

1. Clone repository and enter it:

```bash
git clone <your-repo-url>
cd arxir-trend-paper
```

2. Create and activate virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Configure environment variables:

```bash
cp .env.example .env
# then edit .env
```

## Environment variables

Required:

- `TELEGRAM_BOT_TOKEN`
- `OPENAI_API_KEY` (optional for fallback mode, required for LLM summaries)

Optional:

- `OPENAI_MODEL` (default: `gpt-4o-mini`)
- `ARXIV_MAX_RESULTS` (default: `50`, always enforced minimum 50)
- `DEFAULT_TOP_N` (default: `5`)
- `CACHE_TTL_SECONDS` (default: `1800`)
- `REDIS_URL` (if omitted, in-memory cache is used)
- `ENABLE_SCHEDULER` (`true`/`false`)
- `TELEGRAM_DAILY_CHAT_ID`
- `SCHEDULE_TIME_UTC` (default `08:00`)
- `SCHEDULE_CATEGORY` (default `cs.AI`)
- `SCHEDULE_RANKING` (default `hybrid`)

## Telegram bot setup

1. In Telegram, open `@BotFather`
2. Run `/newbot`
3. Set bot name and username
4. Copy bot token and set `TELEGRAM_BOT_TOKEN`
5. Start chat with your bot and send `/start`

For daily scheduler reports:

1. Add bot to target group/channel
2. Grant send-message permissions
3. Set `TELEGRAM_DAILY_CHAT_ID` (group id like `-100...` or user id)

## Run the service

```bash
python main.py
```

## Commands

Examples:

```text
/papers cs.AI latest
/papers cs.LG impact
/papers cs.CV popularity
/papers cs.CL hybrid 10
/menu
/start
```

## Ranking heuristics

- `latest`: most recently published papers first
- `impact`: weighted heuristic from abstract length, author count, novelty keywords
- `popularity`: title keyword score + author count heuristic
- `hybrid`: weighted combination of impact, popularity, and recency

## Error handling

The app handles and logs:

- arXiv API failures
- invalid ranking input
- empty arXiv results
- Telegram send/handler errors
- OpenAI summarization failures (fallback summary)

## Notes

- The scheduler uses UTC clock time (`SCHEDULE_TIME_UTC`).
- arXiv responses are cached to reduce repeated API calls.
- If `OPENAI_API_KEY` is missing, summaries are extracted from abstracts.
