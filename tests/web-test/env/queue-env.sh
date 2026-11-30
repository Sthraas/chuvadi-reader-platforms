export PATH=/opt/dotnet:$PATH DOTNET_CLI_TELEMETRY_OPTOUT=1 PUB=${PUB:?set PUB} O=${OUT:?set OUT}
B=http://127.0.0.1:6090; Sx=http://127.0.0.1:5691; S=$Sx; P=/tmp/corpus/text-13.pdf
SL="Portal__IdleTimeout=00:00:40 Portal__ExpiryWarning=00:00:10 Portal__ExpiryCheckInterval=00:00:02 Portal__Workers__IdleStop=00:00:05 Portal__Workers__CheckInterval=00:00:02"
E2=/home/claude/wt-verify/tests/web-e2e; T=/home/claude/chuvadi-reader-platforms/tests/web-test
up(){ curl -s -o /dev/null -m 3 http://127.0.0.1:$1/ ; }
ensure(){
 pgrep -f "postgres -D" >/dev/null || { rm -f /tmp/pgdata/postmaster.pid; su postgres -c '/usr/lib/postgresql/16/bin/pg_ctl -D /tmp/pgdata -o "-p 5432 -k /tmp" -l /tmp/pg.log start' >/dev/null; sleep 2; }
 SS=$(cat /tmp/sangam-secret); pgrep -f Sangam.Identity.Server.dll >/dev/null || { (cd /tmp/sangam-pub && ASPNETCORE_ENVIRONMENT=Development Sangam__Issuer=http://localhost:5100/ Sangam__Clients__chuvadi__ClientId=chuvadi-portal Sangam__Clients__chuvadi__Kind=application Sangam__Clients__chuvadi__BaseUrl=http://localhost:5600/ Sangam__Clients__chuvadi__Secret=$SS ASPNETCORE_URLS=http://localhost:5100 nohup dotnet Sangam.Identity.Server.dll > /tmp/sangam.log 2>&1 &); sleep 9; }
 up 6090 || restart; up 5691 || restartS
 up 5600 || { mkdir -p /dev/shm/chvd-5600; (cd $PUB; env ASPNETCORE_ENVIRONMENT=Development ASPNETCORE_URLS=http://localhost:5600 Portal__Mode=Gateway Portal__DataRoot=/dev/shm/chvd-5600 Sangam__Authority=http://localhost:5100/ Sangam__ClientId=chuvadi-portal Sangam__ClientSecret=$SS nohup dotnet ChuvadiReader.Web.dll > /tmp/portal-5600.log 2>&1 & echo $! > /tmp/portal-5600.pid); sleep 5; }
}
restart(){ kill $(cat /tmp/portal-6090.pid) 2>/dev/null; sleep 1; rm -rf /dev/shm/chvd-6090; /tmp/start-portal.sh 6090 Gateway >/dev/null; }
restartS(){ kill $(cat /tmp/portal-5691.pid) 2>/dev/null; sleep 1; rm -rf /dev/shm/chvd-5691; /tmp/start-portal.sh 5691 Gateway $SL >/dev/null; }
run(){ n=$1; shift; r=$(timeout 420 "$@" 2>&1 | grep -E "^(PASS|FAIL)"); echo "$n: $(echo "$r" | grep -c ^PASS) pass, $(echo "$r" | grep -c ^FAIL) fail"; echo "$r" | grep ^FAIL | cut -c1-220; }
cnt(){ n=$1; shift; r=$(timeout 600 "$@" 2>&1 | grep -E "PASS|FAIL"); echo "$n: $(echo "$r" | grep -c PASS) pass, $(echo "$r" | grep -c FAIL) fail"; echo "$r" | grep FAIL | cut -c1-240; }
