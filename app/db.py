import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker

Base = declarative_base()

_engine = None
_session_factory = None
db_session = None


def init_db(flask_app):
    global _engine, _session_factory, db_session

    db_uri = flask_app.config["SQLALCHEMY_DATABASE_URI"]

    # Handle relative sqlite paths: make them relative to the app's root
    if db_uri.startswith("sqlite:///") and not db_uri.startswith("sqlite:////"):
        relative_path = db_uri[len("sqlite:///"):]
        abs_path = os.path.join(flask_app.root_path, "..", relative_path)
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        db_uri = f"sqlite:///{os.path.abspath(abs_path)}"

    _engine = create_engine(db_uri)
    _session_factory = sessionmaker(bind=_engine)
    db_session = scoped_session(_session_factory)

    import app.models  # noqa: F401 — ensure models are registered before create_all
    Base.metadata.create_all(_engine)

    @flask_app.teardown_appcontext
    def shutdown_session(exception=None):
        db_session.remove()

    return db_session


def get_session():
    return db_session
