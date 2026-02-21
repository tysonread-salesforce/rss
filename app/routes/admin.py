from datetime import datetime, timezone
from functools import wraps

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from app.db import get_session
from app.models import Episode, Podcast, Subscriber
from app.services.gdrive import extract_file_id

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin.login"))
        return f(*args, **kwargs)
    return decorated


# --- Auth ---

@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == current_app.config["ADMIN_PASSWORD"]:
            session["admin"] = True
            return redirect(url_for("admin.dashboard"))
        flash("Invalid password.", "error")
    return render_template("login.html")


@admin_bp.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("admin.login"))


# --- Dashboard ---

@admin_bp.route("/")
@login_required
def dashboard():
    db = get_session()
    episodes = db.query(Episode).order_by(Episode.created_at.desc()).all()
    subscriber_count = db.query(Subscriber).filter_by(is_active=True).count()
    return render_template("dashboard.html", episodes=episodes, subscriber_count=subscriber_count)


# --- Podcast Settings ---

@admin_bp.route("/podcast", methods=["GET", "POST"])
@login_required
def podcast_settings():
    db = get_session()
    podcast = db.query(Podcast).first()
    if request.method == "POST":
        podcast.title = request.form.get("title", "").strip() or "My Podcast"
        podcast.description = request.form.get("description", "").strip()
        podcast.author = request.form.get("author", "").strip()
        podcast.artwork_url = request.form.get("artwork_url", "").strip()
        podcast.language = request.form.get("language", "en").strip()
        podcast.updated_at = datetime.now(timezone.utc)
        db.commit()
        flash("Podcast settings saved.")
        return redirect(url_for("admin.podcast_settings"))
    return render_template("podcast_settings.html", podcast=podcast)


# --- Episodes ---

@admin_bp.route("/episodes/new")
@login_required
def new_episode():
    return render_template("episode_form.html", episode=None)


@admin_bp.route("/episodes", methods=["POST"])
@login_required
def create_episode():
    db = get_session()
    gdrive_url = request.form.get("gdrive_url", "").strip()
    file_id = extract_file_id(gdrive_url)
    if not file_id:
        flash("Could not parse Google Drive URL. Please check the link.", "error")
        return redirect(url_for("admin.new_episode"))

    episode = Episode(
        title=request.form.get("title", "").strip(),
        description=request.form.get("description", "").strip(),
        gdrive_url=gdrive_url,
        gdrive_file_id=file_id,
        file_size_bytes=int(request.form.get("file_size_bytes") or 0),
        duration_seconds=_parse_duration(request.form.get("duration", "")),
        mime_type=request.form.get("mime_type", "audio/mpeg").strip() or "audio/mpeg",
        episode_number=int(request.form.get("episode_number") or 0) or None,
        published_at=_parse_datetime(request.form.get("published_at", "")),
    )
    db.add(episode)
    db.commit()
    flash(f'Episode "{episode.title}" created.')
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/episodes/<int:episode_id>/edit")
@login_required
def edit_episode(episode_id):
    db = get_session()
    episode = db.query(Episode).get(episode_id)
    if not episode:
        flash("Episode not found.", "error")
        return redirect(url_for("admin.dashboard"))
    return render_template("episode_form.html", episode=episode)


@admin_bp.route("/episodes/<int:episode_id>", methods=["POST"])
@login_required
def update_episode(episode_id):
    db = get_session()
    episode = db.query(Episode).get(episode_id)
    if not episode:
        flash("Episode not found.", "error")
        return redirect(url_for("admin.dashboard"))

    gdrive_url = request.form.get("gdrive_url", "").strip()
    file_id = extract_file_id(gdrive_url)
    if not file_id:
        flash("Could not parse Google Drive URL.", "error")
        return redirect(url_for("admin.edit_episode", episode_id=episode_id))

    episode.title = request.form.get("title", "").strip()
    episode.description = request.form.get("description", "").strip()
    episode.gdrive_url = gdrive_url
    episode.gdrive_file_id = file_id
    episode.file_size_bytes = int(request.form.get("file_size_bytes") or 0)
    episode.duration_seconds = _parse_duration(request.form.get("duration", ""))
    episode.mime_type = request.form.get("mime_type", "audio/mpeg").strip() or "audio/mpeg"
    episode.episode_number = int(request.form.get("episode_number") or 0) or None
    episode.published_at = _parse_datetime(request.form.get("published_at", ""))
    db.commit()
    flash(f'Episode "{episode.title}" updated.')
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/episodes/<int:episode_id>/publish", methods=["POST"])
@login_required
def toggle_publish(episode_id):
    db = get_session()
    episode = db.query(Episode).get(episode_id)
    if not episode:
        flash("Episode not found.", "error")
        return redirect(url_for("admin.dashboard"))
    episode.is_published = not episode.is_published
    if episode.is_published and not episode.published_at:
        episode.published_at = datetime.now(timezone.utc)
    db.commit()
    state = "published" if episode.is_published else "unpublished"
    flash(f'Episode "{episode.title}" {state}.')
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/episodes/<int:episode_id>/delete", methods=["POST"])
@login_required
def delete_episode(episode_id):
    db = get_session()
    episode = db.query(Episode).get(episode_id)
    if not episode:
        flash("Episode not found.", "error")
        return redirect(url_for("admin.dashboard"))
    title = episode.title
    db.delete(episode)
    db.commit()
    flash(f'Episode "{title}" deleted.')
    return redirect(url_for("admin.dashboard"))


# --- Subscribers ---

@admin_bp.route("/subscribers")
@login_required
def subscribers():
    db = get_session()
    subs = db.query(Subscriber).order_by(Subscriber.created_at.desc()).all()
    base_url = current_app.config["BASE_URL"]
    return render_template("subscribers.html", subscribers=subs, base_url=base_url)


@admin_bp.route("/subscribers", methods=["POST"])
@login_required
def add_subscriber():
    db = get_session()
    username = request.form.get("username", "").strip().lower()
    if not username:
        flash("Username is required.", "error")
        return redirect(url_for("admin.subscribers"))

    existing = db.query(Subscriber).filter_by(username=username).first()
    if existing:
        flash(f'Subscriber "{username}" already exists.', "error")
        return redirect(url_for("admin.subscribers"))

    sub = Subscriber(username=username)
    db.add(sub)
    db.commit()
    flash(f'Subscriber "{username}" added.')
    return redirect(url_for("admin.subscribers"))


@admin_bp.route("/subscribers/<int:sub_id>/toggle", methods=["POST"])
@login_required
def toggle_subscriber(sub_id):
    db = get_session()
    sub = db.query(Subscriber).get(sub_id)
    if not sub:
        flash("Subscriber not found.", "error")
        return redirect(url_for("admin.subscribers"))
    sub.is_active = not sub.is_active
    db.commit()
    state = "activated" if sub.is_active else "revoked"
    flash(f'Subscriber "{sub.username}" {state}.')
    return redirect(url_for("admin.subscribers"))


@admin_bp.route("/subscribers/<int:sub_id>/delete", methods=["POST"])
@login_required
def delete_subscriber(sub_id):
    db = get_session()
    sub = db.query(Subscriber).get(sub_id)
    if not sub:
        flash("Subscriber not found.", "error")
        return redirect(url_for("admin.subscribers"))
    username = sub.username
    db.delete(sub)
    db.commit()
    flash(f'Subscriber "{username}" deleted.')
    return redirect(url_for("admin.subscribers"))


# --- Analytics ---

@admin_bp.route("/analytics")
@login_required
def analytics():
    from app.services.analytics import get_episode_stats, get_overview, get_recent_downloads, get_subscriber_stats

    db = get_session()
    return render_template(
        "analytics.html",
        overview=get_overview(db),
        episode_stats=get_episode_stats(db),
        recent_downloads=get_recent_downloads(db),
        subscriber_stats=get_subscriber_stats(db),
    )


# --- Helpers ---

def _parse_duration(val):
    """Parse duration from HH:MM:SS or total seconds."""
    if not val or not val.strip():
        return 0
    val = val.strip()
    if ":" in val:
        parts = val.split(":")
        try:
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            if len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
        except ValueError:
            return 0
    try:
        return int(val)
    except ValueError:
        return 0


def _parse_datetime(val):
    """Parse a datetime-local form input."""
    if not val or not val.strip():
        return None
    try:
        return datetime.fromisoformat(val).replace(tzinfo=timezone.utc)
    except ValueError:
        return None
