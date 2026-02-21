from flask import Flask

from app.config import Config
from app.db import init_db


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db_session = init_db(app)
    app.db_session = db_session

    # Ensure default podcast record exists
    from app.models import Podcast
    if not db_session.query(Podcast).first():
        db_session.add(Podcast(id=1, title="My Podcast"))
        db_session.commit()

    from app.routes.admin import admin_bp
    from app.routes.feed import feed_bp
    from app.routes.slack import slack_bp

    app.register_blueprint(admin_bp)
    app.register_blueprint(feed_bp)
    app.register_blueprint(slack_bp)

    return app
