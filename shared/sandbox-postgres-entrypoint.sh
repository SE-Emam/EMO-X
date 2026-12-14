#!/bin/sh
# EMO-X sandbox postgres entrypoint (P0-1, R12).
#
# Starts a throwaway PostgreSQL server inside the sandbox container, runs
# the caller's command (psql for R12), then stops the server again. The
# container stays networkless: the server listens on a unix socket inside
# the mounted work dir and never opens a TCP port.
#
# shared/sandbox.py runs this per attempt with
#   docker run --entrypoint /usr/local/bin/emox-postgres-entrypoint \
#              --network=none --read-only ... <image> psql -h <socket> ...
#
# Everything it needs to write lives under /workspace (the only mount).
# Any failure to provide a server prints the marker below and exits 97, so
# the harness records infrastructure ERROR instead of blaming the model.
set -u

PGPORT="${EMOX_PG_PORT:-55433}"
PGSOCK="${EMOX_PG_SOCKET_DIR:-/workspace/.emox-tmp/pgsock}"
PGDATA="${EMOX_PG_DATA_DIR:-/workspace/.emox-tmp/pgdata}"
PGUSER="${EMOX_PG_USER:-postgres}"

fail() {
    echo "EMOX_POSTGRES_UNAVAILABLE: $*" >&2
    exit 97
}

# Alpine ships the server binaries under a versioned bindir
# (/usr/libexec/postgresql<major>/) and adds postgresql-common wrappers on
# PATH. Prefer the real binary so the wrapper's own defaults cannot
# interfere, then fall back to PATH for other layouts.
resolve_bin() {
    _name="$1"
    for _candidate in \
        /usr/libexec/postgresql*/"$_name" \
        /usr/lib/postgresql*/bin/"$_name" \
        /usr/local/pgsql/bin/"$_name"; do
        if [ -x "$_candidate" ]; then
            printf '%s\n' "$_candidate"
            return 0
        fi
    done
    if command -v "$_name" >/dev/null 2>&1; then
        command -v "$_name"
        return 0
    fi
    return 1
}

INITDB="$(resolve_bin initdb)" || fail "initdb not found in the sandbox image"
PGCTL="$(resolve_bin pg_ctl)" || fail "pg_ctl not found in the sandbox image"

mkdir -p "$PGSOCK" "$PGDATA" || fail "cannot create postgres dirs under /workspace"
chmod 0700 "$PGSOCK" "$PGDATA" 2>/dev/null || true

if [ ! -f "$PGDATA/PG_VERSION" ]; then
    "$INITDB" -D "$PGDATA" -U "$PGUSER" -A trust --no-sync >"$PGDATA/initdb.log" 2>&1 \
        || fail "initdb failed: $(tail -n 3 "$PGDATA/initdb.log" 2>/dev/null | tr '\n' ' ')"
fi

# Runtime settings go into postgresql.conf, never through `pg_ctl -o`.
# postgres does not strip quotes from a -c value: the shell strips them, so
# `-c listen_addresses=''` reaches the server as the two-character hostname
# "''", name resolution fails and the postmaster refuses to start. In the
# config file the single quotes are real quotes and the value is the empty
# string, which is what "listen nowhere" means. The cluster is throwaway, so
# appending here is safe and keeps the settings with the data they describe.
cat >>"$PGDATA/postgresql.conf" <<CONF
listen_addresses = ''
unix_socket_directories = '$PGSOCK'
port = $PGPORT
shared_buffers = 16MB
fsync = off
full_page_writes = off
CONF

"$PGCTL" -D "$PGDATA" -w -t 30 -l "$PGDATA/server.log" start >/dev/null 2>&1 \
    || fail "pg_ctl start failed: $(tail -n 3 "$PGDATA/server.log" 2>/dev/null | tr '\n' ' ')"

"$@"
status=$?

"$PGCTL" -D "$PGDATA" -m immediate stop >/dev/null 2>&1 || true
exit "$status"
