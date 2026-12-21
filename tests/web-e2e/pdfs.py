"""Small PDFs the browser tests build for themselves (test tooling only)."""


def large_format_pdf(path):
    """One 1300 x 1300 pt page of lines: larger than A2, so the Reader draws it as an image (D-158)."""
    content = b"".join(b"%d 0 m %d 1300 l " % (x, x) for x in range(0, 1300, 20)) + b"S"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 1300 1300] /Contents 4 0 R >>",
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream"]
    data, offsets = b"%PDF-1.7\n", []
    for n, o in enumerate(objs, 1):
        offsets.append(len(data))
        data += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    xref = len(data)
    data += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    data += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    open(path, "wb").write(data)


def sample_pdf(path, pages=10):
    """A plain text PDF of `pages` pages ("Page 1" …), for the scripts' <some.pdf> (load.py needs 8 or more)."""
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for n in range(1, pages + 1):
        text = b"BT /F1 36 Tf 72 700 Td (Page %d) Tj ET BT /F1 12 Tf 72 660 Td (Chuvadi portal test sample.) Tj ET" % n
        objs.append(b"<< /Length %d >>\nstream\n" % len(text) + text + b"\nendstream")
        content = len(objs)
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>" % content)
        kids.append(len(objs))
    objs[1] = b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids) + b"] /Count %d >>" % pages
    data, offsets = b"%PDF-1.7\n", []
    for n, o in enumerate(objs, 1):
        offsets.append(len(data))
        data += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    xref = len(data)
    data += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    data += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    open(path, "wb").write(data)


def bookmarked_pdf(path):
    """Two pages and one bookmark to page 1: a file a page operation's new file would lose something from (D-198, AT-45)."""
    objs = [b"<< /Type /Catalog /Pages 2 0 R /Outlines 6 0 R /PageMode /UseOutlines >>",
            b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 5 0 R >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 5 0 R >>",
            b"<< /Length 17 >>\nstream\n0 0 m 100 100 l S\nendstream",
            b"<< /Type /Outlines /First 7 0 R /Last 7 0 R /Count 1 >>",
            b"<< /Title (Chapter one) /Parent 6 0 R /Dest [3 0 R /Fit] >>"]
    data, offsets = b"%PDF-1.7\n", []
    for n, o in enumerate(objs, 1):
        offsets.append(len(data))
        data += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    xref = len(data)
    data += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    data += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    open(path, "wb").write(data)


def sign_in_as(ctx, base, name):
    """Development sign-in for a browser context: a person of this run only, named by cookie.

    By cookie, because a closing page's "disconnect" beacon carries cookies but not a test tool's extra headers.
    Of this run only (a time stamp), because a signed-in session now keeps its tabs (D-174): the same name in
    the next run would start with the last run's documents open.
    """
    import time
    who = "%s-%d" % (name, int(time.time() * 1000) % 100000000)
    ctx.add_cookies([{"name": "chvd-dev-user", "value": who, "url": base}])
    return who


def sign_out(ctx, base):
    """Ends the context's session, as "Sign out" does. Call it when a script is done: a signed-in session keeps
    its documents and its worker until it ends (D-174), so people who never sign out pile up for 30 minutes."""
    try:
        ctx.request.get(base + "/signout", max_redirects=0)
    except Exception:  # noqa: BLE001 - the portal may already be gone
        pass
