#!/usr/bin/env bash
# A real Sangam run locally for sangam_signin.py (test tooling only; docs/web/README.md "Testing against a real Sangam").
# Sangam is read-only for us: export a copy with `git archive`, build it there, and point this script at the build.
# Needs PostgreSQL 16 with Sangam's deploy/postgres/init.sql applied. The secret below is a local test value only.
#
#   sangam_local.sh start <Sangam publish folder> <log>     Sangam on :5100, Development, the portal registered as a client
#   sangam_local.sh stop
#
# Then the portal on :5600:
#   portal.sh start <publish> 5600 <data root> <log> Sangam__Authority=http://localhost:5100/ \
#       Sangam__ClientId=chuvadi-portal Sangam__ClientSecret=chuvadi-portal-local-test-secret-0123456789abcdef
set -euo pipefail

secret=chuvadi-portal-local-test-secret-0123456789abcdef
pidfile=/tmp/chvd-sangam.pid

stop() {
    if [[ -f $pidfile ]]; then
        local pid; pid=$(cat "$pidfile")
        kill "$pid" 2>/dev/null || true
        for _ in $(seq 1 20); do kill -0 "$pid" 2>/dev/null || break; sleep 0.25; done
        kill -9 "$pid" 2>/dev/null || true
        rm -f "$pidfile"
    fi
}

case ${1:?start or stop} in
stop) stop ;;
start)
    pub=${2:?Sangam publish folder} log=${3:?log}
    stop
    (
        cd "$pub"
        env ASPNETCORE_ENVIRONMENT=Development ASPNETCORE_URLS=http://localhost:5100 \
            Sangam__Issuer=http://localhost:5100/ \
            Sangam__Clients__chuvadi__ClientId=chuvadi-portal Sangam__Clients__chuvadi__Kind=application \
            Sangam__Clients__chuvadi__BaseUrl=http://localhost:5600/ Sangam__Clients__chuvadi__Secret=$secret \
            nohup dotnet Sangam.Identity.Server.dll > "$log" 2>&1 &
        echo $! > "$pidfile"
    )
    for _ in $(seq 1 120); do
        if curl -fsS -o /dev/null http://localhost:5100/.well-known/openid-configuration 2>/dev/null; then break; fi
        sleep 0.5
    done
    curl -fsS -o /dev/null http://localhost:5100/.well-known/openid-configuration || { echo "Sangam didn't start; see $log" >&2; exit 1; }
    # The back-channel address: Sangam sets it only from its operator console; locally by SQL.
    PGPASSWORD=sangam_dev psql -h localhost -U sangam_identity -d sangam_identity -qc \
        "update apps set back_channel_logout_uri='http://localhost:5600/backchannel-logout' where client_id='chuvadi-portal'"
    ;;
*) echo "usage: sangam_local.sh start|stop …" >&2; exit 2 ;;
esac
