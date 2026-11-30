# Reads a saved PDF back for t_patch35.py (system python, pikepdf; testing only). Prints whether it needs a password
# to open, which passwords open it and as what, the cipher (R), the permission bits (P) and the words on page 1.
# Usage: inspect35.py <file.pdf> [open password] [permissions password]
import sys, subprocess, pikepdf
path = sys.argv[1]; up = sys.argv[2] if len(sys.argv) > 2 else ""; op = sys.argv[3] if len(sys.argv) > 3 else ""
out = {}
try:
    p = pikepdf.open(path); out["opens_without_password"] = True; p.close()
except pikepdf.PasswordError:
    out["opens_without_password"] = False
for label, pw in (("open_pw", up), ("perm_pw", op)):
    if not pw: continue
    try:
        p = pikepdf.open(path, password=pw)
        out[label] = {"opens": True, "as_owner": p.owner_password_matched, "as_user": p.user_password_matched}
        p.close()
    except pikepdf.PasswordError:
        out[label] = {"opens": False}
try:
    p = None
    for pw in (op, up, ""):
        try: p = pikepdf.open(path, password=pw); break
        except pikepdf.PasswordError: continue
    if p is None: raise pikepdf.PasswordError("no password given opens it")
    out["encrypted"] = p.is_encrypted
    if p.is_encrypted:
        e = p.encryption
        out.update(R=e.R, P=e.P, stream=str(e.stream_method), allow={k: getattr(p.allow, k) for k in ("modify_other", "print_highres", "print_lowres", "modify_annotation", "extract")})
    p.close()
except Exception as ex:
    out["error"] = str(ex)[:120]
t = ""
for extra in ([], ["-upw", up] if up else None, ["-opw", op] if op else None):
    if extra is None: continue
    t = subprocess.run(["pdftotext", "-l", "1"] + extra + [path, "-"], capture_output=True, text=True).stdout
    if t.strip(): break
out["page1_words"] = " ".join(t.split())[:120]
print(out)
