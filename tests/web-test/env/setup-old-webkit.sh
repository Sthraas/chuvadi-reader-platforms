#!/bin/bash
# Old WebKit 17.4 (Safari 17 engine) for M-27-type checks: Playwright 1.44 in its own venv, its WebKit in /tmp/oldpw-browsers,
# with the two Ubuntu 22.04 libraries it needs (ICU 70, libvpx 7) copied into the bundle. Test tooling only, never in the product.
set -e
python3 -m venv /tmp/oldpw && /tmp/oldpw/bin/pip install -q "greenlet>=3.1" "pyee==11.1.0" pypdf pillow && /tmp/oldpw/bin/pip install -q --no-deps playwright==1.44.0   # 1.44 pins a greenlet that will not build on Python 3.13
PLAYWRIGHT_BROWSERS_PATH=/tmp/oldpw-browsers PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS=1 /tmp/oldpw/bin/python -m playwright install webkit
mkdir -p /tmp/oldlibs && cd /tmp/oldlibs
# the two .debs come from the Ubuntu 22.04 (jammy) archive; if the shell can't reach it, attach them by hand:
#   libicu70_70.1-2_amd64.deb, libvpx7_1.11.0-2ubuntu2_amd64.deb
curl -sSfL -O http://archive.ubuntu.com/ubuntu/pool/main/i/icu/libicu70_70.1-2_amd64.deb; curl -sSfL -O http://archive.ubuntu.com/ubuntu/pool/main/libv/libvpx/libvpx7_1.11.0-2ubuntu2_amd64.deb   # apt has no jammy lists here
for d in *.deb; do dpkg-deb -x $d x; done
for b in /tmp/oldpw-browsers/webkit-*/minibrowser-wpe/lib /tmp/oldpw-browsers/webkit-*/minibrowser-gtk/lib; do cp -a x/usr/lib/x86_64-linux-gnu/libicu*.so.70* x/usr/lib/x86_64-linux-gnu/libvpx.so.7* $b/; done
echo "Run old WebKit with: PLAYWRIGHT_BROWSERS_PATH=/tmp/oldpw-browsers PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS=1 /tmp/oldpw/bin/python <script> ... webkit"
