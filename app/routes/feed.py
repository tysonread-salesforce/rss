from datetime import datetime, timezone

from flask import Blueprint, Response, abort, current_app, request

from app.db import get_session
from app.models import Download, Episode, Subscriber
from app.services.feed_generator import generate_feed
from app.services.gdrive import stream_file

feed_bp = Blueprint("feed", __name__)


@feed_bp.route("/feed/<username>/<token>")
def serve_feed(username, token):
    db = get_session()
    subscriber = (
        db.query(Subscriber)
        .filter_by(username=username, token=token, is_active=True)
        .first()
    )
    if not subscriber:
        abort(404)

    subscriber.last_feed_access = datetime.now(timezone.utc)
    db.commit()

    base_url = current_app.config["BASE_URL"]
    feed_xml = generate_feed(db, base_url, username, token)
    if not feed_xml:
        abort(500)

    return Response(feed_xml, content_type="application/rss+xml; charset=utf-8")


@feed_bp.route("/feed/<username>/<token>/episode/<int:episode_id>")
def serve_episode(username, token, episode_id):
    db = get_session()
    subscriber = (
        db.query(Subscriber)
        .filter_by(username=username, token=token, is_active=True)
        .first()
    )
    if not subscriber:
        abort(404)

    episode = db.query(Episode).filter_by(id=episode_id, is_published=True).first()
    if not episode:
        abort(404)

    # Log download (deduplicate: one per subscriber per episode per day)
    today = datetime.now(timezone.utc).date()
    existing = (
        db.query(Download)
        .filter_by(subscriber_id=subscriber.id, episode_id=episode.id)
        .filter(Download.downloaded_at >= datetime(today.year, today.month, today.day, tzinfo=timezone.utc))
        .first()
    )
    if not existing:
        dl = Download(
            subscriber_id=subscriber.id,
            episode_id=episode.id,
            user_agent=request.headers.get("User-Agent", ""),
            ip_address=request.remote_addr or "",
        )
        db.add(dl)
        db.commit()

    # Stream from Google Drive
    generate, content_type, content_length = stream_file(episode.gdrive_file_id)

    headers = {"Content-Type": content_type}
    if content_length:
        headers["Content-Length"] = content_length
    headers["Accept-Ranges"] = "bytes"

    return Response(generate(), headers=headers)
