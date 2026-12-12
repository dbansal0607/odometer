"""Run schema migrations as owner and provision a least-privilege API role."""
import os
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import create_engine

command.upgrade(Config("alembic.ini"),"head")
engine=create_engine(os.environ["DATABASE_URL"])
with engine.begin() as conn:
    raw=conn.connection.driver_connection
    if not raw.execute("SELECT 1 FROM pg_roles WHERE rolname='odo_runtime'").fetchone():
        raw.execute("CREATE ROLE odo_runtime LOGIN")
    raw.execute(sql.SQL("ALTER ROLE odo_runtime PASSWORD {}").format(sql.Literal(os.environ["ODO_DB_PASSWORD"])))
    raw.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    raw.execute("GRANT USAGE ON SCHEMA public TO odo_runtime")
    raw.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO odo_runtime")
    raw.execute("GRANT INSERT ON device,contract,evidence,incident,period,outbox,webhook,enrollment TO odo_runtime")
    raw.execute("GRANT UPDATE(state,stripe,frozen) ON period TO odo_runtime")
    raw.execute("GRANT UPDATE(attempts,first_attempt,retry_after,sent) ON outbox TO odo_runtime")
    raw.execute("GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO odo_runtime")
