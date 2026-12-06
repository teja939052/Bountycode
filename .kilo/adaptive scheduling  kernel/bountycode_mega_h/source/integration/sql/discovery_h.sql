BEGIN;
CREATE TABLE IF NOT EXISTS bc_discovery_session (
 id text PRIMARY KEY, owner text NOT NULL, mission text NOT NULL,
 state jsonb NOT NULL, expires_at timestamptz NOT NULL, revoked_at timestamptz,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS bc_discovery_owner_idx ON bc_discovery_session(owner,expires_at);
CREATE TABLE IF NOT EXISTS bc_discovery_request (
 session_id text NOT NULL REFERENCES bc_discovery_session(id) ON DELETE CASCADE,
 request_id text NOT NULL, fingerprint text NOT NULL, response jsonb NOT NULL,
 PRIMARY KEY(session_id,request_id)
);
ALTER TABLE bc_discovery_session ENABLE ROW LEVEL SECURITY;
ALTER TABLE bc_discovery_request ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON bc_discovery_session,bc_discovery_request FROM PUBLIC;
COMMIT;
