import hashlib
import hmac
import time

from flask import Blueprint, current_app, jsonify, request

from app.db import get_session
from app.models import Subscriber

slack_bp = Blueprint("slack", __name__, url_prefix="/slack")


def _verify_slack_request():
    """Verify that the request actually came from Slack."""
    signing_secret = current_app.config["SLACK_SIGNING_SECRET"]
    if not signing_secret:
        return True  # Skip verification if not configured (dev mode)

    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")

    if not timestamp or not signature:
        return False

    # Reject requests older than 5 minutes
    if abs(time.time() - int(timestamp)) > 300:
        return False

    sig_basestring = f"v0:{timestamp}:{request.get_data(as_text=True)}"
    my_signature = "v0=" + hmac.new(
        signing_secret.encode(), sig_basestring.encode(), hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(my_signature, signature)


def _ephemeral(text):
    """Return a Slack ephemeral response (only visible to the user)."""
    return jsonify({"response_type": "ephemeral", "text": text})


@slack_bp.route("/subscribe", methods=["POST"])
def subscribe():
    if not _verify_slack_request():
        return _ephemeral("Request verification failed."), 401

    db = get_session()
    username = request.form.get("user_name", "").strip().lower()
    slack_user_id = request.form.get("user_id", "")

    if not username:
        return _ephemeral("Could not determine your username.")

    existing = db.query(Subscriber).filter_by(username=username).first()

    if existing and not existing.is_active:
        return _ephemeral(
            "Your access has been revoked. Please contact the podcast admin."
        )

    if existing and existing.is_active:
        base_url = current_app.config["BASE_URL"]
        feed_url = f"{base_url}/feed/{existing.username}/{existing.token}"
        return _ephemeral(
            f"You're already subscribed! Your feed URL:\n`{feed_url}`\n\n"
            f"Add this URL to your podcast app (Apple Podcasts, Overcast, Pocket Casts, etc.)"
        )

    sub = Subscriber(username=username, slack_user_id=slack_user_id)
    db.add(sub)
    db.commit()

    base_url = current_app.config["BASE_URL"]
    feed_url = f"{base_url}/feed/{sub.username}/{sub.token}"

    return _ephemeral(
        f"You're subscribed! Here's your private feed URL:\n`{feed_url}`\n\n"
        f"*How to add it to your podcast app:*\n"
        f"- *Apple Podcasts:* Library > tap menu (...) > Add a Show by URL\n"
        f"- *Overcast:* + > Add URL\n"
        f"- *Pocket Casts:* Search > paste URL\n"
        f"- *Spotify:* Not supported (no custom RSS feeds)\n\n"
        f"This URL is unique to you — please don't share it."
    )


@slack_bp.route("/unsubscribe", methods=["POST"])
def unsubscribe():
    if not _verify_slack_request():
        return _ephemeral("Request verification failed."), 401

    db = get_session()
    slack_user_id = request.form.get("user_id", "")
    username = request.form.get("user_name", "").strip().lower()

    sub = db.query(Subscriber).filter_by(slack_user_id=slack_user_id).first()
    if not sub:
        sub = db.query(Subscriber).filter_by(username=username).first()

    if not sub:
        return _ephemeral("You don't appear to have a subscription.")

    if not sub.is_active:
        return _ephemeral("Your subscription is already inactive.")

    sub.is_active = False
    db.commit()

    return _ephemeral(
        "You've been unsubscribed. Your feed URL will no longer work. "
        "Use /subscribe if you'd like to re-subscribe."
    )
