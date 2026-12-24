-- Synthetic schema for the row guard (invented service).
CREATE TABLE policies (id bigint PRIMARY KEY, tenant bigint NOT NULL, resource bigint NOT NULL,
  policy_number text NOT NULL, holder text NOT NULL, ssn4 text NOT NULL, premium_cents bigint NOT NULL);
CREATE TABLE acl (tenant bigint NOT NULL, resource bigint NOT NULL, deny boolean NOT NULL);
CREATE TABLE field_rules (role bigint NOT NULL, field bigint NOT NULL);
\copy policies FROM '/data/policies.tsv'
\copy acl FROM '/data/acl.tsv'
\copy field_rules FROM '/data/field_rules.tsv'
CREATE INDEX ON policies (resource, id);
CREATE INDEX ON acl (tenant);
ANALYZE;
