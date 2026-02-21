from datetime import datetime, timezone

from lxml import etree

from app.models import Episode, Podcast


def generate_feed(db_session, base_url, username, token):
    """Generate an RSS podcast feed XML for a specific subscriber."""
    podcast = db_session.query(Podcast).first()
    if not podcast:
        return None

    ITUNES_NS = "http://www.itunes.com/dtds/podcast-1.0.dtd"
    ATOM_NS = "http://www.w3.org/2005/Atom"
    nsmap = {"itunes": ITUNES_NS, "atom": ATOM_NS}

    rss = etree.Element("rss", version="2.0", nsmap=nsmap)
    channel = etree.SubElement(rss, "channel")

    feed_url = f"{base_url}/feed/{username}/{token}"

    _text(channel, "title", podcast.title)
    _text(channel, "description", podcast.description or podcast.title)
    _text(channel, "language", podcast.language or "en")
    _text(channel, "link", feed_url)

    _text(channel, f"{{{ITUNES_NS}}}author", podcast.author or "")
    _text(channel, f"{{{ITUNES_NS}}}explicit", "no")

    if podcast.artwork_url:
        etree.SubElement(channel, f"{{{ITUNES_NS}}}image", href=podcast.artwork_url)
        image = etree.SubElement(channel, "image")
        _text(image, "url", podcast.artwork_url)
        _text(image, "title", podcast.title)
        _text(image, "link", feed_url)

    etree.SubElement(
        channel, f"{{{ATOM_NS}}}link",
        href=feed_url, rel="self", type="application/rss+xml",
    )

    now = datetime.now(timezone.utc)
    episodes = (
        db_session.query(Episode)
        .filter(Episode.is_published.is_(True))
        .filter(Episode.published_at <= now)
        .order_by(Episode.published_at.desc())
        .all()
    )

    for ep in episodes:
        item = etree.SubElement(channel, "item")
        _text(item, "title", ep.title)
        _text(item, "description", ep.description or "")
        _text(item, "guid", f"{base_url}/episode/{ep.id}")

        audio_url = f"{base_url}/feed/{username}/{token}/episode/{ep.id}"
        etree.SubElement(
            item, "enclosure",
            url=audio_url,
            length=str(ep.file_size_bytes or 0),
            type=ep.mime_type or "audio/mpeg",
        )

        if ep.published_at:
            _text(item, "pubDate", _rfc822(ep.published_at))

        if ep.duration_seconds:
            hours, remainder = divmod(ep.duration_seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            _text(item, f"{{{ITUNES_NS}}}duration", f"{hours:02d}:{minutes:02d}:{seconds:02d}")

        if ep.episode_number:
            _text(item, f"{{{ITUNES_NS}}}episode", str(ep.episode_number))

    return etree.tostring(rss, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def _text(parent, tag, text):
    el = etree.SubElement(parent, tag)
    el.text = text
    return el


def _rfc822(dt):
    """Format a datetime as RFC 822 (required by RSS)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.strftime("%a, %d %b %Y %H:%M:%S %z")
