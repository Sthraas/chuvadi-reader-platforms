// D-10 shell keyboard: Ctrl K (command bar), Ctrl O (open), bare 1–4 (modes) and any
// shortcut a registered command declares (e.g. "Ctrl P", "Ctrl B", "F11", "T").
// The Reader's own keys (Ctrl F/Z/W/Tab/±/0, arrows, Esc) stay in reader.js.
let ref = null;
let handler = null;

// NEW-4: these still reach the app while a text box has focus.
const APP_KEYS_WHILE_TYPING = new Set(['Ctrl S', 'Ctrl Shift S', 'Ctrl O', 'Ctrl P']);
const READER_OWNED = new Set(['Ctrl F', 'Ctrl Z', 'Ctrl W', 'Ctrl Shift W', 'Ctrl Alt W', 'Ctrl Tab', 'Ctrl Shift Tab',
    'Ctrl =', 'Ctrl +', 'Ctrl -', 'Ctrl _', 'Ctrl 0', 'Escape', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown',
    'PageUp', 'PageDown', 'Home', 'End', ' ']);

function combo(e) {
    let k = e.key;
    if (k === 'Control' || k === 'Shift' || k === 'Alt' || k === 'Meta') return null;
    if (k.length === 1) k = k.toUpperCase();
    const parts = [];
    if (e.ctrlKey || e.metaKey) parts.push('Ctrl');
    if (e.altKey) parts.push('Alt');
    if (e.shiftKey && k.length > 1) parts.push('Shift');
    else if (e.shiftKey && /[A-Z]/.test(k) && (e.ctrlKey || e.metaKey)) parts.push('Shift');
    parts.push(k);
    return parts.join(' ');
}

// A radio group moves with the arrow keys, Home and End, and the row moved to is chosen (the usual radio
// behaviour). Every role="radiogroup" in the app gets it: the encoding list, the segmented choices, Print's pages.
function radioKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return false;
    const step = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1 }[e.key];
    if (step === undefined && e.key !== 'Home' && e.key !== 'End') return false;
    const radio = e.target && e.target.closest ? e.target.closest('[role="radio"]') : null;
    const group = radio && radio.closest('[role="radiogroup"]');
    if (!group) return false;
    const rows = [...group.querySelectorAll('[role="radio"]')].filter(r => !r.disabled);
    const at = rows.indexOf(radio);
    if (at < 0 || rows.length < 2) return false;
    const to = e.key === 'Home' ? 0 : e.key === 'End' ? rows.length - 1 : (at + step + rows.length) % rows.length;
    e.preventDefault();
    e.stopPropagation();
    if (to !== at) {
        try { rows[to].focus({ preventScroll: false }); } catch { }
        rows[to].click();
    }
    return true;
}

// BUG-02 / BUG-10: a key that opens a field (Ctrl K's command bar, Ctrl B's new bookmark name) goes through .NET,
// and the field is drawn and focused a moment later. Keys typed in that moment went to the page: lost, or taken as
// one-key commands ("layer" searched "ayer"). They are held here and put into the field when it takes the focus.
let typeAhead = null;
export const FindTypeAheadMs = 3000;   // M-36: the Intel VM took over 1.5 s to focus the Find box
export function expectTyping(ms) { typeAhead = { buf: '', until: performance.now() + (ms || 1500) }; }
function typeAheadKey(e) {
    if (!typeAhead) return false;
    if (performance.now() > typeAhead.until) { typeAhead = null; return false; }
    if (e.ctrlKey || e.metaKey || e.altKey) return false;
    if (e.key.length === 1) typeAhead.buf += e.key;
    else if (e.key === 'Backspace') typeAhead.buf = typeAhead.buf.slice(0, -1);
    else if (e.key === 'Escape') { typeAhead = null; return false; }
    else return false;
    e.preventDefault(); e.stopPropagation();
    return true;
}
function typeAheadFocus(e) {
    const t = e.target;
    if (!typeAhead || !t || (t.tagName !== 'INPUT' && t.tagName !== 'TEXTAREA') || t.classList.contains('mk-caret-hold')) return;
    const held = typeAhead;
    if (performance.now() > held.until) { typeAhead = null; return; }
    // After the focus has settled (a field that selects its text on focus has done so): a field that opens with
    // its text selected (a new bookmark's "Page 13") is typed over, as a person would.
    // WT-33: keys typed in that moment are still held (typeAheadKey keeps taking them until the timer below), so they
    // go in after the ones before them. Let through, they reached the field first and the word came out of order
    // ("alyer" for "layer", WebKit at 30 ms between keys).
    setTimeout(() => {
        if (typeAhead === held) typeAhead = null;
        if (!held.buf) return;
        const selectedAll = t.selectionStart === 0 && t.selectionEnd === t.value.length && t.value.length > 0;
        t.value = selectedAll ? held.buf : t.value + held.buf;
        try { t.setSelectionRange(t.value.length, t.value.length); } catch { }
        t.dispatchEvent(new Event('input', { bubbles: true }));
    }, 0);
}

export function init(dotnetRef) {
    ref = dotnetRef;
    document.removeEventListener('focusin', typeAheadFocus, true);
    document.addEventListener('focusin', typeAheadFocus, true);
    if (handler) document.removeEventListener('keydown', handler, true);
    handler = (e) => {
        const t = e.target;
        const tag = t && t.tagName;
        const editing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable);
        const c = combo(e);
        if (!c) return;
        if (radioKey(e)) return;
        if (c === 'Ctrl K') { e.preventDefault(); e.stopPropagation(); expectTyping(); ref.invokeMethodAsync('OnShellKey', c); return; }
        // WT-33: while keys held for a field that has just taken the focus are put in, the next ones join them there.
        if (editing && typeAhead && typeAheadKey(e)) return;
        if (editing) {
            // NEW-4 (Windows Test re-test, 2 Dec): in a text box the app's own Save, Save as, Open and Print were
            // swallowed. They go to the app now; the field's value is handed over first (a field bound on "change"
            // would otherwise keep what was typed to itself until it lost focus).
            if (APP_KEYS_WHILE_TYPING.has(c) && tag !== 'SELECT') {
                e.preventDefault();
                try { t.dispatchEvent(new Event('change', { bubbles: true })); } catch { }
                ref.invokeMethodAsync('OnShellKey', c);
                return;
            }
            // NEW-4: Escape in a Mark text box lets go of it (the box stays, selected); the page's keys work again.
            if (c === 'Escape' && t.classList && t.classList.contains('mk-ta')) { try { t.blur(); } catch { } return; }
            return;
        }
        if (typeAheadKey(e)) return;   // BUG-02 / BUG-10
        if (c === 'Ctrl B') expectTyping();   // the new bookmark's name field is on its way
        // AT-17: a selected text box takes plain typing — the key goes into the box (the caret is moved there before
        // the key is applied), not to a one-key command ("i" opened the image picker while typing a note).
        if (e.key.length === 1 && !(e.ctrlKey || e.metaKey || e.altKey)) {
            const box = document.querySelector('.mk-text.sel .mk-ta');
            if (box) { try { box.focus({ preventScroll: true }); } catch { } return; }
        }
        // M-36 (15-Intel, Mac Test run 49264851389): Ctrl F's Find box is drawn, then focused a moment later (on the VM,
        // more than 1.5 s); the first letters typed went to the page. Held as for Ctrl K until the box takes the focus.
        if (c === 'Ctrl F' && document.querySelector('.rdesk')) expectTyping(FindTypeAheadMs);
        if (READER_OWNED.has(c)) return;
        if (c === 'Ctrl O' || c === 'Ctrl P' || c === 'Ctrl S' || c === 'Ctrl Shift S' || c === 'Ctrl B' || c === 'F11' || c === 'Ctrl Y') {
            e.preventDefault();
        }
        // Bare digits 1–4, letters and function keys go to the shell; it runs whichever
        // registered command declares that key (and ignores the rest).
        const bare = !(e.ctrlKey || e.metaKey || e.altKey);
        if (bare && /^(?:[1-4A-Z]|F\d{1,2})$/.test(c) === false) return;
        ref.invokeMethodAsync('OnShellKey', c);
    };
    document.addEventListener('keydown', handler, true);
    if (!wheel) { wheel = tabWheel; document.addEventListener('wheel', wheel, { passive: false }); }
    watchTabs();
    watchRails();
    // ST15 (D-214): below 760 px the opened side bar floats over the page; the layout hears when the window is
    // that narrow, so a pick can close it. Nothing is sent while the window is wider.
    if (!narrow && window.matchMedia) {
        narrow = window.matchMedia('(max-width: 759px)');
        narrowChange = () => { if (ref) ref.invokeMethodAsync('OnNarrow', narrow.matches).catch(() => { }); };
        narrow.addEventListener('change', narrowChange);
        if (narrow.matches) narrowChange();
    }
}
let narrow = null, narrowChange = null;

export function focusSelect(el) { try { el.focus(); el.select(); } catch { } }

export function scrollIntoView(el) { try { el.scrollIntoView({ block: 'nearest' }); } catch { } }

// The tab strip has no scroll bar: the active tab is kept in view, and the mouse wheel over the strip moves it
// sideways.
let wheel = null;
function tabWheel(e) {
    const strip = e.target && e.target.closest ? e.target.closest('.topbar .rtabs') : null;
    if (!strip || strip.scrollWidth <= strip.clientWidth || e.ctrlKey) return;
    const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
    if (!d) return;
    strip.scrollLeft += d;
    e.preventDefault();
}

let lastActive = null;
function revealActiveTab() {
    const tab = document.querySelector('.topbar .rtabs .rtab.active');
    if (!tab || tab === lastActive) return;
    lastActive = tab;
    try { tab.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch { }
}

// Watches the page for a different active tab (a switch, an open, a close) and brings it into view.
let tabWatch = null;
function watchTabs() {
    if (tabWatch) return;
    tabWatch = new MutationObserver(() => revealActiveTab());
    tabWatch.observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
    revealActiveTab();
}

export function dispose() {
    if (handler) document.removeEventListener('keydown', handler, true);
    if (wheel) document.removeEventListener('wheel', wheel, { passive: false });
    if (tabWatch) tabWatch.disconnect();
    if (narrow && narrowChange) narrow.removeEventListener('change', narrowChange);
    document.removeEventListener('focusin', typeAheadFocus, true);
    typeAhead = null;
    handler = null; ref = null; wheel = null; tabWatch = null; lastActive = null; narrow = null; narrowChange = null;
}

// M-30 (D-236, option 2): a side rail opens when a mouse or pen comes onto it, not only on :hover, which some Macs (the
// macOS 15 Intel VM) didn't report until a first click; so a click on an item acts at once.
// D-248 (a), from Mac Test's event log (run 49157078211): on that VM one physical click arrives as a touch pointer
// and a twin mouse pointer (M-29), and can deliver two `click` events. A toggle then flips on and straight back off.
// So:
// - a touch hover makes no visible change (the rail doesn't open under a finger, or under the twin's touch half);
// - the rail closes when a mouse or pen leaves it, or on a press anywhere outside it, never on a touch lift;
// - a second click on the same control within 400 ms from a *different* pointer is the twin's, and is dropped. A real
//   double-click comes from one pointer, so it is untouched; so is every system with one pointer per click.
let railsOn = false;
let lastClick = null;
export const TwinClickMs = 400;
// M-34 (macOS 26, Mac Test run 49232918547): an Accessibility press (VoiceOver's VO-Space) brings a stand-in mouse
// pointer at 0,0 with no movement. Its pointerover would open a rail and it takes pointer capture; macOS 15 lets go
// with a pointerout, macOS 26 never does, and the next real drag on the page is lost. So a stand-in neither opens a
// rail nor keeps capture, and the rail closes once the press's pointerless click has acted. A stand-in is a mouse
// pointer at 0,0 with no movement that comes just after a touch on the same rail (the log: touch over and down, then
// the stand-in), so a real mouse, even one resting in the corner, is never taken for one.
export const StandInMs = 1000;
export const StandInAfterTouchMs = 300;
let standIn = null;     // { id, at } of the last stand-in pointer seen
let lastTouch = null;   // { rail, at } of the last touch over or down on a rail
const recentStandIn = (e, id) => standIn !== null && e.timeStamp - standIn.at < StandInMs && (id === undefined || id === standIn.id);
export function watchRails() {
    if (railsOn) return;
    railsOn = true;
    const railOf = n => (n && n.closest ? n.closest('.srail') : null);
    const noteTouch = e => { if (e.pointerType === 'touch' && railOf(e.target)) lastTouch = { rail: railOf(e.target), at: e.timeStamp }; };
    const isStandIn = e => e.pointerType === 'mouse' && e.clientX === 0 && e.clientY === 0 && !e.movementX && !e.movementY
        && lastTouch !== null && e.timeStamp - lastTouch.at < StandInAfterTouchMs && railOf(e.target) === lastTouch.rail;
    document.addEventListener('pointerover', e => {
        if (e.pointerType === 'touch') { noteTouch(e); return; }
        if (isStandIn(e)) { standIn = { id: e.pointerId, at: e.timeStamp }; return; }
        const r = railOf(e.target);
        if (r && !r.classList.contains('open')) r.classList.add('open');
    }, true);
    document.addEventListener('pointerout', e => {
        if (e.pointerType === 'touch') return;
        const r = railOf(e.target);
        if (r && !r.contains(e.relatedTarget)) r.classList.remove('open');
    }, true);
    // M-30 (15-Intel, Mac Test run 49253385084) shares the shape: the VM's touch pointer takes capture at 0,0 on a
    // rail control, and in the misses the next real clicks are lost. A capture taken at 0,0 on a rail, by any pointer,
    // is never a real finger or mouse there, so it is let go too.
    document.addEventListener('gotpointercapture', e => {
        const atOrigin = e.clientX === 0 && e.clientY === 0 && !e.movementX && !e.movementY && railOf(e.target) !== null;
        if (!recentStandIn(e, e.pointerId) && !atOrigin) return;
        try { e.target.releasePointerCapture(e.pointerId); } catch { /* already gone */ }
    }, true);
    document.addEventListener('pointerdown', e => {
        noteTouch(e);
        for (const r of document.querySelectorAll('.srail.open')) {
            if (!r.contains(e.target)) r.classList.remove('open');
        }
    }, true);
    document.addEventListener('click', e => {
        // The press's own click has no pointer: once it has acted, put away the rail the stand-in may have opened.
        if (!(typeof e.pointerId === 'number' && e.pointerId > 0 && e.pointerType) && recentStandIn(e)) {
            const r = railOf(e.target);
            if (r) setTimeout(() => r.classList.remove('open'), 0);
            standIn = null;
        }
        const control = e.target && e.target.closest ? e.target.closest('button, [role="button"], [role="menuitem"], [role="switch"], [role="tab"], a, label, input') : null;
        if (!control) { lastClick = null; return; }
        // A pointer's own click only: a keyboard's (Enter, Space) has no pointer type and is never a twin.
        const id = typeof e.pointerId === 'number' && e.pointerId > 0 && e.pointerType ? e.pointerId : null;
        const now = e.timeStamp;
        if (lastClick && lastClick.control === control && id !== null && lastClick.id !== null && id !== lastClick.id
            && now - lastClick.at < TwinClickMs) {
            e.preventDefault();
            e.stopImmediatePropagation();
            lastClick = null;   // one twin per click
            return;
        }
        lastClick = { control, id, at: now };
    }, true);
}
