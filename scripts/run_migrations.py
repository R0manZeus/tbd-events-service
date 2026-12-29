import os

from sqlalchemy.engine import URL

database_url = URL.create(
    drivername="postgresql+psycopg",
    username="events_migrator",
    password=os.environ["EVENTS_MIGRATOR_PASSWORD"],
    host="postgres.postgres-system.svc.cluster.local",
    port=5432,
    database="tradedbydesign",
)

os.environ["DATABASE_URL"] = database_url.render_as_string(hide_password=False)

os.execvp("alembic", ["alembic", "upgrade", "head"])
