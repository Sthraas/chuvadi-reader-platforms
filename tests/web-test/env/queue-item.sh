. /tmp/queue-env.sh; set -- $1 $2 $3 $4
case "$1" in
 chrome|chromium|firefox|webkit) br=$1; cd $E2; case $2 in
   flows) run flows python3 flows.py $B $P $O /tmp/portal-6090.log --browser $br;;
   page_images) run page_images python3 page_images.py $B $O --browser $br;;
   reload) run reload python3 reload.py $B $P $O --browser $br;;
   leave_guard) run leave_guard python3 leave_guard.py $B $P --browser $br;;
   close_card) run close_card python3 close_card.py $B $P $O --browser $br;;
   mark_zoom) run mark_zoom python3 mark_zoom.py $B $P --browser $br;;
   office_limits) run office_limits python3 office_limits.py $B $O --browser $br;;
   sangam) run sangam python3 sangam_signin.py http://localhost:5600 http://localhost:5100 $O --browser $br;;
   expiry) run expiry python3 expiry.py $Sx $P $O --data-root /dev/shm/chvd-5691 --browser $br;;
   comeback) run comeback python3 comeback.py $Sx $P /dev/shm/chvd-5691 --browser $br;;
   gone_browser) run gone_browser python3 gone_browser.py $Sx $P /dev/shm/chvd-5691 --browser $br;;
   gone_browser_kill) run gone_browser_kill python3 gone_browser.py $Sx $P /dev/shm/chvd-5691 --browser $br --kill;;
   arrange_signout) run arrange_signout python3 arrange_signout.py $B $P $O --browser $br;;
   encoding_picker) run encoding_picker python3 encoding_picker.py $B $O --browser $br; restart;;
  esac;;
 linger) timeout 280 python3 $T/linger.py $Sx $2 $3 /dev/shm/chvd-5691 240 2>&1 | tail -2;;
 c) cd $T; e=$2; case "$2 $3" in
   "comeback3 ") restartS; cd $E2; for i in 1 2 3; do cnt "comeback firefox run $i" python3 comeback.py $S /tmp/corpus/text-13.pdf /dev/shm/chvd-5691 --browser firefox; done;;
   *" restart") restart; restartS; echo "== $e";;
   *" mark_position") timeout 900 python3 mark_position.py $B $O $e > $O/mp-$e.txt 2>&1; echo "mark_position $e: $(grep -c ^PASS $O/mp-$e.txt) pass, $(grep -c ^FAIL $O/mp-$e.txt) fail";;
   *" zoom_tools") cnt zoom_tools python3 zoom_tools.py $B $O $e;;
   *" close_card_probe") cnt close_card_probe python3 close_card_probe.py $B $S $O $e;;
   *" excel_p29") cnt excel_p29 python3 excel_p29.py $B $O $e;;
   *" holds_probe") cnt holds_probe python3 holds_probe.py $B /dev/shm/chvd-6090 $O $e;;
   *" encoding_probe") cnt encoding_probe python3 encoding_probe.py $B $O $e;;
   *" leave_prompt") cnt leave_prompt python3 leave_prompt.py $B $e;;
   *" reload_tabs") cnt reload_tabs python3 reload_tabs.py $B $S $e;;
   *" page_image_sec") cnt page_image_sec python3 page_image_sec.py $B $O $e;;
   *" verify_fixes") cnt verify_fixes python3 verify_fixes.py $B /tmp/portal-6090.log /tmp/corpus $O $e;;
   *" fidelity") timeout 400 python3 fidelity_check.py $B /tmp/portal-6090.log /tmp/fid $O $e /tmp/fid/fid.docx /tmp/fid/fid.xlsx /tmp/fid/fid-lo.docx /tmp/fid/fid-lo.xlsx 2>&1 | grep -oE '\[[a-z]+\] [a-z.-]+: .*exact' | sed 's/opened in [0-9]* ms, 0 page(s); //' | tr '\n' ' '; echo; timeout 280 python3 fidelity_check.py $B /tmp/portal-6090.log /tmp/fid $O $e /tmp/fid/fid.docx /tmp/fid/fid.xlsx 2>&1 | grep -iE "tokens|missing|of [0-9]+" | head -4 | cut -c1-160;;
   "webkit17 m27") restart; export PLAYWRIGHT_BROWSERS_PATH=/tmp/oldpw-browsers PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS=1; timeout 900 /tmp/oldpw/bin/python mark_position.py $B $O webkit > $O/mp-webkit17.txt 2>&1; echo "mark_position webkit17: $(grep -c ^PASS $O/mp-webkit17.txt) pass, $(grep -c ^FAIL $O/mp-webkit17.txt) fail"; cnt "zoom_tools webkit17" /tmp/oldpw/bin/python zoom_tools.py $B $O webkit;;
   *" p34") cnt p34_probe python3 p34_probe.py $B $O $e;;
   *" signout_reach_save") cnt "signout_reach $e save" python3 signout_reach.py $B /dev/shm/chvd-6090 $e ${4:-8} save;;
   *" signout_reach_discard") cnt "signout_reach $e discard" python3 signout_reach.py $B /dev/shm/chvd-6090 $e ${4:-6} discard;;
   *" d206") cnt "d206 $e" python3 d206_probe.py $B $O $e; cnt "d206 $e phone" python3 d206_probe.py $B $O $e phone;;
   *" p36") cnt "p36 $e" python3 p36_probe.py $B /dev/shm/chvd-6090 $O $e; cnt "p36 $e phone" python3 p36_probe.py $B /dev/shm/chvd-6090 $O $e phone;;
   *" sessionpath") cnt "session_path $e" python3 session_path_probe.py $B /dev/shm/chvd-6090 $O $e;;
   *" d223") cnt "d223 $e" python3 d223_probe.py $B $O $e /dev/shm/chvd-6090;;
   *" typeahead") cnt "typeahead $e (20, no gap)" python3 typeahead_probe.py $B $e 20 0;;
   "large ") restart; timeout 900 python3 large_xlsx_check.py $B /tmp/bigx chromium 2>&1 | cut -c1-200;;
   "sec ") restart; timeout 1100 python3 sec_browser.py $B /tmp/corpus $O/sec /tmp/portal-6090.log /dev/shm/chvd-6090 2>&1 | grep -E "^FAIL|pass,|watcher" | sed 's/.*\(watcher next-page [0-9]*\).*/\1/' | sort | uniq -c | sort -rn | head -12;;
   "cleanup "*) restart; echo "cleanup_race $3 (reload 1.5 s): $(timeout 600 python3 cleanup_race.py $B /dev/shm/chvd-6090 /tmp/portal-6090.log $3 5 1.5 2>&1 | grep SUMMARY)";;
  esac;;
esac
