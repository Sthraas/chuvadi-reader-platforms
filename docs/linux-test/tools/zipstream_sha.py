# Size and SHA-256 of each file in a zip read from stdin (a GitHub artifact, without saving it to disk):
#   gh api repos/Sthraas/chuvadi-reader-platforms/actions/artifacts/ID/zip | python3 zipstream_sha.py
import sys, io, zipfile, hashlib
z = zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read()))
for i in z.infolist():
    if i.is_dir(): continue
    h = hashlib.sha256()
    with z.open(i) as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    print(f"{i.file_size}\t{h.hexdigest()}\t{i.filename}")
