# Private RSS Podcast Host

A self-hosted private podcast distribution app. Each subscriber gets a unique, unguessable RSS feed URL. Audio files are stored on Google Drive and proxied through the app for download tracking.

## Features

- **Unique feed URLs** per subscriber — revoke access anytime
- **Admin web UI** — manage episodes, subscribers, podcast settings
- **Google Drive integration** — paste a share link, audio is proxied to listeners
- **Slack self-serve** — `/subscribe` and `/unsubscribe` slash commands
- **Download analytics** — per-episode, per-subscriber tracking
- **Docker deployment** — single `docker-compose up`

## Quick Start

```bash
# 1. Clone and configure
cp .env.example .env
# Edit .env with your settings (SECRET_KEY, ADMIN_PASSWORD, BASE_URL)

# 2. Run with Docker
docker-compose up -d

# 3. Open admin UI
open http://localhost:8000/admin/login
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | Yes | Random string for Flask sessions |
| `ADMIN_PASSWORD` | Yes | Password for the admin web UI |
| `BASE_URL` | Yes | Public URL of your instance (e.g. `https://podcast.example.com`) |
| `SLACK_SIGNING_SECRET` | For Slack | From your Slack app settings |
| `DATABASE_URL` | No | SQLite URI (default: `sqlite:///data/podcast.db`) |
| `PORT` | No | Port to expose (default: `8000`) |

## Adding Episodes

1. Upload your audio file to Google Drive
2. Right-click → Share → "Anyone with the link"
3. Copy the share URL
4. In the admin UI, create a new episode and paste the URL
5. Publish when ready

## Slack Setup

1. Create a Slack App at https://api.slack.com/apps
2. Add two Slash Commands:
   - `/subscribe` → `https://your-domain.com/slack/subscribe`
   - `/unsubscribe` → `https://your-domain.com/slack/unsubscribe`
3. Copy the **Signing Secret** from Basic Information → set as `SLACK_SIGNING_SECRET`
4. Install the app to your workspace

## AWS Deployment (EC2)

```bash
# On your EC2 instance:
sudo yum install -y docker docker-compose   # Amazon Linux
sudo systemctl start docker

git clone <this-repo> && cd rss
cp .env.example .env
# Edit .env

docker-compose up -d
```

For HTTPS, put an Application Load Balancer or nginx reverse proxy with Let's Encrypt in front.

## Architecture

```
Podcast App ──→ /feed/{user}/{token} ──→ RSS XML (unique per subscriber)
                                            │
                                            ▼
Podcast App ──→ /feed/{user}/{token}/episode/{id} ──→ Stream from Google Drive
                                                        + log download
```

- **Flask** web framework
- **SQLite** database (file on disk)
- **Google Drive** audio storage (proxied, not direct links)
- **Pico CSS** for the admin UI
