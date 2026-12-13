# Compare two Linux Test outputs, ignoring numbers (timings, pids, sizes, temp names) and the order of lines and of
# keys inside {...}. Prints "SAME (order/numbers only)" or the lines only in one of them (< first, > second).
# Usage: python3 cmp.py <old.txt> <new.txt>
import re, sys, collections
def norm(l):
    l = re.sub(r"chvd-home-[a-z0-9_]+", "chvd-home-X", l)
    l = re.sub(r"\d+(\.\d+)?", "#", l)
    return " ".join(sorted(re.split(r"[\s,{}\[\]:'\"]+", l)))
def load(p): return [l.rstrip("\n") for l in open(p, errors="replace") if not l.startswith("[timing]")]
A, B = load(sys.argv[1]), load(sys.argv[2])
ca, cb = collections.Counter(map(norm, A)), collections.Counter(map(norm, B))
oa = [l for l in A if ca[norm(l)] > cb[norm(l)]]; ob = [l for l in B if cb[norm(l)] > ca[norm(l)]]
name = sys.argv[2].rsplit("/", 1)[-1]
if not oa and not ob: print(f"{name}: SAME (order/numbers only)")
else:
    print(f"{name}: {len(oa) + len(ob)} differing lines")
    for l in oa: print("   <", l)
    for l in ob: print("   >", l)
