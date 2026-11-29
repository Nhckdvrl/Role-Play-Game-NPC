"""Analysis of mech_mask_matrix.py: dependence (TV) on the unknown fact and the known fact, and (design prior) P(prior container),
for full / view / readout mask / readout mask in layer quarter 2.  usage: analyze_mask_matrix.py SET TAG [TAG ...]"""
import json
import os
import sys
from collections import defaultdict

SET = sys.argv[1]
fams = {f["fid"]: f for f in json.load(open(os.path.expanduser("~/rp_mech/matrix/families.json")))}
C = ("full", "view", "mask", "mask_q1")
for tag in sys.argv[2:]:
    acc = defaultdict(list)
    for l in open(os.path.expanduser(f"~/rp_mech/{SET}/mask/mask_{tag}.jsonl")):
        o = json.loads(l); f = o["id"].split("|")
        if SET == "matrix2":
            fid, design, cc, wr, role, _, d, mode, opt = f; wf = opt[-1]
        else:
            fid, cc, wr, role, _, d, mode, wf = f; design = "sem"
        for c in C:
            p = o[c]; acc[(fid, design, cc, wr, role, d, mode, c)].append(p if wf == "1" else 1 - p)
    P = {k: sum(x) / len(x) for k, x in acc.items()}
    print(f"## readout masking {SET} {tag}: TV unknown fact (signed) || TV known fact{' | P(prior container), unknown fact' if SET == 'matrix2' else ''}")
    for design in (("lex", "prior") if SET == "matrix2" else ("sem",)):
        for mode in ("P", "EU"):
            for wr in ("explicit", "implicit"):
                cells = defaultdict(list)
                for fid in sorted({k[0] for k in P}):
                    nm = fams[fid]["names"]; k = int(fid.split("n")[1])
                    for role, kf, uf in ((nm[0][0], 1, 2), (nm[1][0], 2, 1)):
                        for fi, w in ((uf, "unk"), (kf, "kn")):
                            for oth in (0, 1):
                                cc = lambda x: (f"{x}{oth}" if fi == 1 else f"{oth}{x}")
                                for c in C:
                                    a = P.get((fid, design, cc(0), wr, role, f"D{fi}", mode, c)); b = P.get((fid, design, cc(1), wr, role, f"D{fi}", mode, c))
                                    if a is None or b is None:
                                        continue
                                    cells[(c, w, "tv")].append(abs(a - b)); cells[(c, w, "sg")].append(a - b)
                                    if design == "prior" and w == "unk":
                                        pr = (k // 2 + oth + fi) % 2; cells[(c, w, "pr")].append(((a + b) / 2) if pr == 0 else (1 - (a + b) / 2))
                if not cells:
                    continue
                m = lambda x: sum(x) / len(x) if x else float("nan")
                out = []
                for c in C:
                    t = f"{c} {m(cells[(c, 'unk', 'tv')]):.2f} ({m(cells[(c, 'unk', 'sg')]):+.2f}) || {m(cells[(c, 'kn', 'tv')]):.2f}"
                    if design == "prior":
                        t += f" | prior {m(cells[(c, 'unk', 'pr')]):.2f}"
                    out.append(t)
                print(f"  {design:5s} {mode:2s} {wr:8s} n={len(cells[('full', 'unk', 'tv')])}:  " + "   ".join(out))
