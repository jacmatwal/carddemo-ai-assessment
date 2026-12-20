# Independent cross-check of trace_sample.py: over-limit rejects (rule V3) in file order.
# Separate code path (awk, binary floats with a 0.0001 tolerance); checks coding slips only.
# Run from the repo root:
#   awk -f assessment/scripts/trace_v3_check.awk app/data/ASCII/cardxref.txt app/data/ASCII/acctdata.txt app/data/ASCII/dailytran.txt
function z(f,  l, d, s) {                       # zoned decimal, trailing overpunch sign, 2 decimals
    l = substr(f, length(f), 1); s = 1; d = index("{ABCDEFGHI", l)
    if (d == 0) { d = index("}JKLMNOPQR", l); s = -1 }
    return s * (substr(f, 1, length(f) - 1) (d - 1)) / 100
}
FILENAME ~ /cardxref/ { x[substr($0, 1, 16)] = substr($0, 26, 11); next }
FILENAME ~ /acctdata/ { a = substr($0, 1, 11); lim[a] = z(substr($0, 25, 12))
                        cc[a] = z(substr($0, 79, 12)); cd[a] = z(substr($0, 91, 12)); next }
{   a = x[substr($0, 263, 16)]; m = z(substr($0, 133, 11)); t = cc[a] - cd[a] + m
    if (lim[a] >= t - 0.0001) { if (m >= 0) cc[a] += m; else cd[a] += m }
    else { r++; acc[a] = 1 } }
END { n = 0; for (k in acc) n++; print "rejects:", r, "accounts:", n }
