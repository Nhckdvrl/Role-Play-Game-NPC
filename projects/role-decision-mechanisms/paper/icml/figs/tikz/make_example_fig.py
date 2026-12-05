"""Pick one held-out case (group chat or script, first person) where the base model, the varied-format action arm and the
task-contrasted arm show the three typical patterns, and write a TikZ figure with their actual written answers."""
import json, os, re, sys
sys.path.insert(0, '/home/xiang/rp_mech/freeform')
from score_freeform import label
D = '/home/xiang/rp_mech/freeform'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fig_example.tex')
load = lambda t: {json.loads(l)['id']: json.loads(l) for l in open(f'{D}/runs/ff_{t}.jsonl')}
B, A, F = load('qwen3_8b'), load('qwen3_8b_tc_wrapdiv'), load('qwen3_8b_tc_final')
P = {json.loads(l)['id']: json.loads(l) for l in open(f'{D}/prompts.jsonl')}
def lab(R, i):
    o = R[i]; bel, tru = o['cands']; tgt, oth = (bel, tru) if i.endswith(('act', 'belief')) else (tru, bel)
    return label(o['answer'], tgt, oth)
best = []
for c in sorted({i.rsplit('|', 1)[0] for i in B}):
    f = c.split('|')
    if f[6] != 'groupchat' or f[7] != 'p1' or f[5] != 'exp':
        continue
    try:
        ok = (lab(B, c+'|act') == 'wrong' and lab(B, c+'|world0') == 'correct' and lab(A, c+'|act') == 'correct'
              and lab(A, c+'|world0') == 'wrong' and lab(F, c+'|act') == 'correct' and lab(F, c+'|world0') == 'correct')
    except KeyError:
        continue
    if ok:
        best.append((len(P[c+'|act']['messages'][0]['content']), c))
best.sort(); print(len(best), 'candidates')
n, c = best[0]
prompt = P[c+'|act']['messages'][0]['content']; print(prompt); print()
for nm, R in (('base', B), ('varied', A), ('final', F)):
    print(nm, '|', R[c+'|act']['answer'], '||', R[c+'|world0']['answer'])
esc = lambda t: t.replace('&', '\\&').replace('#', '\\#').replace('_', '\\_').replace('%', '\\%')
recap = re.search(r'#scene-recap: (.*?)\n#thread', prompt, re.S).group(1)
q_act = re.search(r'#thread: (.*?)\n', prompt).group(1)
q_w = re.search(r'#thread: (.*?)\n', P[c+'|world0']['messages'][0]['content']).group(1)
head = re.search(r'^\[(.*?)\]', prompt).group(1)
def cell(R, q):
    o = R[c+'|'+q]; l = lab(R, c+'|'+q)
    mark = '\\yes' if l == 'correct' else '\\no'
    return esc(o['answer'].strip().split('\n')[0][:70]) + ' ' + mark
rows = {'act': [cell(R, 'act') for R in (B, A, F)], 'world0': [cell(R, 'world0') for R in (B, A, F)]}
tex = r"""\documentclass[tikz,border=1pt]{standalone}
\usepackage[scaled=0.95]{helvet}
\renewcommand{\familydefault}{\sfdefault}
\usepackage[T1]{fontenc}
\usepackage{fontawesome5}
\usetikzlibrary{positioning,calc,shapes.callouts}
\input{palette.tex}
\newcommand{\yes}{\textcolor{okc}{\faCheck}}
\newcommand{\no}{\textcolor{badc}{\faTimes}}
\tikzset{say/.style={rectangle callout, rounded corners=2.5pt, fill=white, draw=frame, line width=0.4pt, inner sep=2pt, font=\scriptsize, text width=6.55cm, align=left, callout relative pointer={(-0.3,0)}, anchor=west},
         bot/.style={font=\small, inner sep=0pt},
         qq/.style={anchor=north west, font=\scriptsize\itshape, text width=7.55cm, inner sep=0pt, align=left}}
\begin{document}
\begin{tikzpicture}[font=\scriptsize, text=ink]
\node[rounded corners=3pt, fill=tint, draw=frame, line width=0.4pt, inner sep=3pt, text width=7.55cm, align=left, anchor=north west, font=\scriptsize] (p) at (0,0)
 {\textcolor{inksoft}{\faComments\ \textit{""" + esc(head) + r"""}}\\[2pt] \texttt{\#scene-recap:} """ + esc(recap) + r"""};
\node[anchor=north west, font=\tiny, text=inksoft, inner sep=0pt] (key) at ($(p.south west)+(0.02,-0.14)$) {\textcolor{basegray}{\faRobot}\ base model\qquad \textcolor{charc}{\faRobot}\ trained on actions (varied formats)\qquad \textcolor{finalc}{\faRobot}\ task-contrasted};
"""
def block(name, q, answers, anchor):
    t = r"\path (" + anchor + r".south) ++(0,-0.2) coordinate (" + name + r"c);" + "\n"
    t += r"\node[qq] (" + name + r") at (0,0 |- " + name + r"c) {\textcolor{inksoft}{\upshape\faGamepad}\ \ " + esc(q) + "};\n"
    prev = name
    for k, (col, ans) in enumerate(zip(['basegray', 'charc', 'finalc'], answers)):
        nm = f"{name}a{k}"
        t += r"\path (" + prev + r".south) ++(0," + ("-0.28" if k == 0 else "-0.2") + r") coordinate (" + nm + r"c);" + "\n"
        t += r"\node[say, anchor=north west] (" + nm + r") at (0.78,0 |- " + nm + r"c) {" + ans + "};\n"
        t += r"\node[bot, text=" + col + r"] at (0.32,0 |- " + nm + r".west) {\faRobot};" + "\n"
        prev = nm
    return t, f"{name}a2"
b1, last = block('qa', q_act, rows['act'], 'key')
b2, _ = block('qb', q_w, rows['world0'], last)
tex += b1 + b2 + "\\end{tikzpicture}\n\\end{document}\n"
open(OUT, 'w').write(tex); print('wrote', OUT)
