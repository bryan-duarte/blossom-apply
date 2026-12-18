# Postgres for hosts that cannot mount the init folder (Railway): the same image
# as docker-compose.yml, with the init scripts built in.
FROM pgvector/pgvector:1.0.0-pg17-trixie
COPY infra/postgres/init/ /docker-entrypoint-initdb.d/
