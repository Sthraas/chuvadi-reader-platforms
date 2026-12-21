#!/usr/bin/env bash
# Starts or stops a portal from a `dotnet publish` folder, for the browser checks (test tooling only).
#
#   portal.sh start <publish folder> <port> <data root> <log> [NAME=VALUE …]   gateway mode, Development sign-in
#   portal.sh stop <port>
#
# Extra NAME=VALUE pairs are passed to the portal as environment (e.g. Portal__IdleTimeout=00:00:40). The data root is
# emptied first, so each start is a fresh portal. The process id goes to <data root>.pid beside the data root.
set -euo pipefail

cmd=${1:?start or stop}
pidfile() { echo "/tmp/chvd-portal-$1.pid"; }

stop() {
    local port=$1 f; f=$(pidfile "$port")
    if [[ -f $f ]]; then
        local pid; pid=$(cat "$f")
        # The gateway ends its workers when it goes (D-24); give it a moment, then make sure.
        kill "$pid" 2>/dev/null || true
        for _ in $(seq 1 20); do kill -0 "$pid" 2>/dev/null || break; sleep 0.25; done
        kill -9 "$pid" 2>/dev/null || true
        rm -f "$f"
    fi
}

case $cmd in
stop)
    stop "${2:?port}"
    ;;
start)
    publish=${2:?publish folder} port=${3:?port} root=${4:?data root} log=${5:?log}
    shift 5
    stop "$port"
    rm -rf "$root"; mkdir -p "$root"
    (
        cd "$publish"
        env ASPNETCORE_ENVIRONMENT=Development ASPNETCORE_URLS="http://127.0.0.1:$port" \
            Portal__Mode=Gateway Portal__DataRoot="$root" \
            "Logging__LogLevel__Microsoft.AspNetCore=Information" "$@" \
            nohup dotnet ChuvadiReader.Web.dll > "$log" 2>&1 &
        echo $! > "$(pidfile "$port")"
    )
    for _ in $(seq 1 120); do
        if curl -fsS -o /dev/null "http://127.0.0.1:$port/healthz" 2>/dev/null; then exit 0; fi
        sleep 0.5
    done
    echo "portal on $port didn't answer /healthz; see $log" >&2
    exit 1
    ;;
*)
    echo "usage: portal.sh start|stop …" >&2; exit 2
    ;;
esac
