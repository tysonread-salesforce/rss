from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from app.models import Download, Episode, Subscriber


def get_overview(db_session):
    """Return high-level stats for the analytics dashboard."""
    total_subscribers = db_session.query(Subscriber).count()
    active_subscribers = db_session.query(Subscriber).filter_by(is_active=True).count()
    total_episodes = db_session.query(Episode).filter_by(is_published=True).count()
    total_downloads = db_session.query(Download).count()

    return {
        "total_subscribers": total_subscribers,
        "active_subscribers": active_subscribers,
        "revoked_subscribers": total_subscribers - active_subscribers,
        "total_episodes": total_episodes,
        "total_downloads": total_downloads,
    }


def get_episode_stats(db_session):
    """Return download counts per episode."""
    rows = (
        db_session.query(
            Episode.id,
            Episode.title,
            Episode.episode_number,
            func.count(Download.id).label("download_count"),
        )
        .outerjoin(Download, Download.episode_id == Episode.id)
        .filter(Episode.is_published.is_(True))
        .group_by(Episode.id)
        .order_by(Episode.published_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "title": r.title,
            "episode_number": r.episode_number,
            "download_count": r.download_count,
        }
        for r in rows
    ]


def get_recent_downloads(db_session, days=30, limit=100):
    """Return recent download activity."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db_session.query(Download, Subscriber.username, Episode.title)
        .join(Subscriber, Download.subscriber_id == Subscriber.id)
        .join(Episode, Download.episode_id == Episode.id)
        .filter(Download.downloaded_at >= cutoff)
        .order_by(Download.downloaded_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "username": r.username,
            "episode_title": r.title,
            "downloaded_at": r.Download.downloaded_at,
            "user_agent": r.Download.user_agent,
        }
        for r in rows
    ]


def get_subscriber_stats(db_session):
    """Return download counts per subscriber."""
    rows = (
        db_session.query(
            Subscriber.id,
            Subscriber.username,
            Subscriber.is_active,
            func.count(Download.id).label("download_count"),
            func.max(Download.downloaded_at).label("last_download"),
        )
        .outerjoin(Download, Download.subscriber_id == Subscriber.id)
        .group_by(Subscriber.id)
        .order_by(Subscriber.username)
        .all()
    )
    return [
        {
            "id": r.id,
            "username": r.username,
            "is_active": r.is_active,
            "download_count": r.download_count,
            "last_download": r.last_download,
        }
        for r in rows
    ]
