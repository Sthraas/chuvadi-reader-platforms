#!/bin/bash
# Linux Test machine setup after a workspace reset (Ubuntu 24.04, root with sudo). Then: python3 mkfx_all.py <worktree>.
#   mkenv.sh <platform/linux commit> [NN]   -> SDK, packages, CUPS queue, worktree /home/claude/lxNN, build /home/claude/uitestNN
set -e
SHA=${1:?commit}; NN=${2:-32}; R=/home/claude/chuvadi-reader-platforms
[ -x /home/claude/.dotnet/dotnet ] || { curl -sSfL -o /tmp/dotnet-install.sh https://raw.githubusercontent.com/dotnet/install-scripts/main/src/dotnet-install.sh
  bash /tmp/dotnet-install.sh --version 10.0.114 --install-dir /home/claude/.dotnet; }
export PATH=/home/claude/.dotnet:$PATH DOTNET_ROOT=/home/claude/.dotnet
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq mutter xdotool wmctrl cups cups-bsd printer-driver-cups-pdf \
  libgtk-4-dev libwebkitgtk-6.0-dev gcc pkg-config qpdf >/dev/null
pgrep -x cupsd >/dev/null || { setsid cupsd -f >/dev/null 2>&1 & sleep 2; }
lpstat -p ChuvadiPDF >/dev/null 2>&1 || { sudo lpadmin -p ChuvadiPDF -E -v cups-pdf:/ -m lsb/usr/cups-pdf/CUPS-PDF_opt.ppd; sudo lpadmin -d ChuvadiPDF; }
pip list 2>/dev/null | grep -qi pikepdf || pip install --break-system-packages -q pikepdf reportlab openpyxl
cd $R && git fetch -q origin && git worktree add -f /home/claude/lx$NN $SHA -q
cd /home/claude/lx$NN && bash scripts/setup-feed.sh >/dev/null && { [ -f global.json ] && mv global.json /tmp/global.json.lx$NN || true; }
# -p:WarningsNotAsErrors=NU1903: B-47 (NuGet audit on Microsoft.Extensions.Validation 10.0.0) until it's fixed
dotnet publish src/ChuvadiReader.Linux -c Release -r linux-x64 --self-contained false -p:UiTest=true \
  -p:WarningsNotAsErrors=NU1903 -o /home/claude/uitest$NN | grep -E " error |-> /home/claude/uitest"
