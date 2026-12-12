from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
    CREATE TABLE enrollment (
        period text PRIMARY KEY REFERENCES period,
        buyer text NOT NULL REFERENCES organization,
        contract text NOT NULL REFERENCES contract,
        activated timestamptz NOT NULL DEFAULT now()
    );
    CREATE TRIGGER immutable_enrollment BEFORE UPDATE OR DELETE ON enrollment
      FOR EACH ROW EXECUTE FUNCTION reject_mutation();
    """)


def downgrade():
    raise RuntimeError("Preserve service enrollment history.")
