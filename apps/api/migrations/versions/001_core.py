from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
    CREATE TABLE organization (id text PRIMARY KEY, name text NOT NULL);
    INSERT INTO organization VALUES ('merchant','Precision CNC India'),('buyer','Dubai Precision Works');
    CREATE TABLE machine (id text PRIMARY KEY, buyer text REFERENCES organization, merchant text REFERENCES organization);
    INSERT INTO machine VALUES ('CNC-001','buyer','merchant');
    CREATE TABLE device (id text PRIMARY KEY, machine text UNIQUE REFERENCES machine, public_key text NOT NULL);
    CREATE TABLE contract (fingerprint text PRIMARY KEY, terms jsonb NOT NULL);
    CREATE TABLE period (id text PRIMARY KEY, machine text REFERENCES machine, contract text REFERENCES contract,
      starts bigint NOT NULL, ends bigint NOT NULL, state text NOT NULL DEFAULT 'OPEN',
      frozen jsonb, stripe jsonb NOT NULL DEFAULT '{}', UNIQUE(machine,starts));
    CREATE TABLE evidence (machine text REFERENCES machine, device text REFERENCES device, seq bigint NOT NULL,
      nonce text NOT NULL, hash text NOT NULL UNIQUE, envelope jsonb NOT NULL,
      PRIMARY KEY(device,seq), UNIQUE(device,nonce));
    CREATE TABLE incident (id bigserial PRIMARY KEY, reason text NOT NULL, blocking boolean NOT NULL,
      period text REFERENCES period, created timestamptz NOT NULL DEFAULT now());
    CREATE TABLE outbox (period text PRIMARY KEY REFERENCES period, op_id text NOT NULL UNIQUE,
      stamp bigint NOT NULL, first_attempt bigint, attempts integer NOT NULL DEFAULT 0,
      retry_after bigint NOT NULL DEFAULT 0, sent boolean NOT NULL DEFAULT false);
    CREATE TABLE webhook (id text PRIMARY KEY, kind text NOT NULL, invoice text, result text NOT NULL);
    CREATE FUNCTION reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
      BEGIN RAISE EXCEPTION 'immutable record'; END $$;
    CREATE TRIGGER immutable_evidence BEFORE UPDATE OR DELETE ON evidence FOR EACH ROW EXECUTE FUNCTION reject_mutation();
    CREATE TRIGGER immutable_contract BEFORE UPDATE OR DELETE ON contract FOR EACH ROW EXECUTE FUNCTION reject_mutation();
    CREATE TRIGGER immutable_device BEFORE UPDATE OR DELETE ON device FOR EACH ROW EXECUTE FUNCTION reject_mutation();
    """)


def downgrade():
    raise RuntimeError("Preserve existing evidence. Restore a separate development database instead.")
