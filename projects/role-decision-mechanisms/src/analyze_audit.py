"""Analyze the API audits (and Claude's blind read when present).
usage: analyze_audit.py AUDITOR1 [AUDITOR2 ...]   (tags of ~/rp_mech/audit/runs/{set}_{tag}.jsonl; 'claude' reads claude_labels.jsonl)
Reports per set:
  - auditor agreement (raw and Cohen's kappa) and answer coverage;
  - reference label = consensus of the auditors (items where they disagree are reported and excluded);
  - men / act: each story-blind judge's precision and recall against the reference, per bucket and re-weighted to the
    population with the bucket sizes in weights.json, plus the re-weighted true leak / mention rate (full stories) and
    the false-positive rate on removed stories;
  - T: agreement of the reference with the constructed key."""
import json
import os
import sys
from collections import Counter, defaultdict

D = os.path.expanduser("~/rp_mech/audit")
tags = sys.argv[1:]


def labels(s, tag):
    f = f"{D}/claude_labels.jsonl" if tag == "claude" else f"{D}/runs/{s}_{tag}.jsonl"
    if not os.path.exists(f):
        return {}
    return {o["id"]: o["answer"] for o in map(json.loads, open(f)) if o.get("answer") and o["id"].startswith(s + "|")}


def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b); pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


W = json.load(open(f"{D}/weights.json"))
for s in ("men", "act", "T"):
    rows = {o["id"]: o for o in map(json.loads, open(f"{D}/{s}.jsonl"))}
    L = {t: labels(s, t) for t in tags}
    print(f"## {s}  ({len(rows)} items)  coverage " + ", ".join(f"{t} {len(L[t])}" for t in tags))
    for i in range(len(tags)):
        for j in range(i + 1, len(tags)):
            common = [k for k in rows if k in L[tags[i]] and k in L[tags[j]]]
            if common:
                po, kp = kappa([L[tags[i]][k] for k in common], [L[tags[j]][k] for k in common])
                print(f"  agreement {tags[i]} vs {tags[j]}: {po:.2f} (kappa {kp:.2f}, n={len(common)})")
    api = [t for t in tags if t != "claude"]
    ref = {k: L[api[0]][k] for k in rows if all(k in L[t] for t in api) and len({L[t][k] for t in api}) == 1}
    print(f"  reference (API auditors agree): {len(ref)} / {len(rows)}")
    if s == "T":
        key = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "human_audit_T_key.json")))
        kk = {f"T|{e['item']}": e["key"] for e in key}
        agree = [ref[k] == str(kk.get(k, "")).strip().upper()[:1] for k in ref if k in kk]
        print(f"  reference vs constructed key: {sum(agree)}/{len(agree)}")
        continue
    pos = "YES" if s == "men" else "A"
    for J, col in (("qwen", f"{s}_q"), ("gemma", f"{s}_g")):
        by = defaultdict(lambda: [0, 0, 0, 0])  # tp fp fn tn per bucket
        for k, r in rows.items():
            if k not in ref:
                continue
            y = ref[k] == pos; p = r[col] >= .5
            by[r["bucket"]][0 if (p and y) else 1 if (p and not y) else 2 if (not p and y) else 3] += 1
        # re-weight: each bucket's counts scaled to its population size
        tp = fp = fn = 0.0
        for b, (a, c, d, e) in by.items():
            n = a + c + d + e; w = W[s][b] / n if n else 0
            tp += a * w; fp += c * w; fn += d * w
        prec = tp / (tp + fp) if tp + fp else float("nan"); rec = tp / (tp + fn) if tp + fn else float("nan")
        print(f"  judge {J}: re-weighted precision {prec:.2f} recall {rec:.2f}; per bucket (tp,fp,fn,tn) " +
              " ".join(f"{b}{tuple(v)}" for b, v in sorted(by.items())))
    # re-weighted true positive rate in the population (all replies in the pool)
    num = den = 0.0
    for b in W[s]:
        ks = [k for k in ref if rows[k]["bucket"] == b]
        if ks:
            frac = sum(ref[k] == pos for k in ks) / len(ks); num += frac * W[s][b]; den += W[s][b]
    print(f"  re-weighted reference rate of '{pos}' in the pool: {num / den:.3f}" if den else "")
    rm = [k for k in ref if rows[k]["cond"] == "removed"]
    if rm:
        print(f"  '{pos}' on removed stories (should be ~0 for men): {sum(ref[k] == pos for k in rm)}/{len(rm)}")
