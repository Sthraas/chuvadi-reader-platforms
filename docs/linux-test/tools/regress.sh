#!/bin/bash
# Linux Test full regression, one part per call so each stays under 10 minutes:
#   regress.sh NN list            -> the part names
#   regress.sh NN <part>          -> runs it, output /home/claude/mk/out/NN-<part>.txt
#   regress.sh NN cmp MM          -> compares every NN-* with MM-* (cmp.py)
# Needs: APP (UiTest build dir), LX (that worktree's tools/linux), fixtures from mkfx_all.py, .NET on PATH.
NN=$1; PART=$2
export PATH=/home/claude/.dotnet:$PATH DOTNET_ROOT=${DOTNET_ROOT:-/home/claude/.dotnet}
: "${APP:?set APP}" "${LX:?set LX}"
P=/usr/bin/python3.12; T=$(cd "$(dirname "$0")" && pwd); M=/home/claude/mk; O=$M/out; mkdir -p $O
X=$LX/../../tests/ChuvadiReader.Tests/Fixtures/Office/layout.xlsx
declare -A C
for s in portal stale stalegnome ending gnome fallback refused refusedgnome empty nobus deadbus kinds; do
  C[session-$s]="t_session.py $M/sess $M/mark-rot.pdf $s"; done
for s in tabs close window excel; do C[p29-$s]="t_patch29.py $M/p29 $M/mark-rot.pdf $X $s"; done
for s in bookmarks arrange find; do C[p32-$s]="t_patch32.py $M/p32 /home/claude/lt/five-pages.pdf $M/find-top.pdf $s"; done
C[p32-findfoot]="t_patch32.py $M/p32 /home/claude/lt/five-pages.pdf $T/../fixtures/find-page3-foot.pdf findfoot"
for s in redaction signature pageops bind excel; do C[p33-$s]="t_patch33.py $M/p33 $M/p33w $s"; done
for s in restricted note userpw silent viewonly d223 d223b d223d; do C[p35-$s]="t_patch35.py $M/p35 $M/p35w $s"; done
for s in d225a merge split bind wt32 at33 b40; do C[p36-$s]="t_patch36.py $M/p35 $M/p36w $s $X"; done
for s in engine crash again draw hang mem backoff parent synth scroll vstall vkill job sig41; do
  C[p38-$s]="t_patch38.py $M/p38 $M/crash $s"; done
C[pager]="t_pager.py $M/three-sheets.xlsx $M/three-sheets-b.xlsx /home/claude/lt/five-pages.pdf"
C[encoding]="t_encoding.py $M/enc"; C[pinchmark]="t_pinchmark.py"; C[pinch]="t_pinch.py"
for z in 54 100 150; do C[mark-$z]="PINCH=$z t_mark.py $M/mark-rot.pdf $O 0"; done
C[final]="t_final.py"; C[multi]="t_multi.py /home/claude/crop/rot4.pdf"; C[drag]="t_drag.py /home/claude/crop/rot4.pdf"
C[print]="t_print.py /home/claude/crop/rot4.pdf"; C[crop]="t_crop.py /home/claude/crop/crop.pdf"
C[remote-cups]="LX:remote-cups-test.py \$APP /home/claude/lt/five-pages.pdf $M/rc$NN"
C[d205]="t_d205.py \$APP /home/claude/lt/five-pages.pdf $M/d205 \$LX"
for s in links narrow; do C[bl67-$s]="t_bl67.py $M/p38 $M/bl67w $s"; done
C[bl67-press]="t_bl67.py $M/p35 $M/bl67w press"
for s in reopen repeat close hang; do C[recover-$s]="t_recover.py $M/p38 $s"; done
C[bl67-held-pdf]="t_bl67.py $M/p38 $M/bl67w held pdf"; C[linkorder]="t_linkorder.py"
case "$PART" in
  list) printf '%s\n' "${!C[@]}" | sort; exit 0 ;;
  cmp) for f in $O/$NN-*.txt; do b=${f##*/$NN-}; [ -f $O/$3-$b ] && python3 $T/cmp.py $O/$3-$b $f | head -30; done; exit 0 ;;
esac
cmd=${C[$PART]:?unknown part $PART (try: list)}
case "$PART" in final|multi|drag|print|crop) pgrep -x cupsd >/dev/null || { setsid cupsd -f >/dev/null 2>&1 & sleep 2; } ;;
  remote-cups) pkill -x cupsd; sleep 1 ;; esac
cd /home/claude
if [[ $cmd == PINCH=* ]]; then env ${cmd%% *} timeout 590 $P $T/${cmd#* } > $O/$NN-$PART.txt 2>&1
elif [[ $cmd == LX:* ]]; then eval timeout 590 $P $LX/${cmd#LX:} > $O/$NN-$PART.txt 2>&1
else eval timeout 590 $P $T/$cmd > $O/$NN-$PART.txt 2>&1; fi
echo "$PART rc $?"; tail -3 $O/$NN-$PART.txt | cut -c1-200
