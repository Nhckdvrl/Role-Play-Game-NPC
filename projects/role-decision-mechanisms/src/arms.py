"""Training arms and their checkpoint tags (three seeds per arm and family), shared by the table and figure scripts.
Seed 1 of most arms and seeds 2-3 of Qwen3-8B action / belief only / task-contrasted were scored in the pre-registered Freeze 2
run; the other seeds and the two controls (formats not shared, stories not shared) were added after it (results/*_r3_*)."""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "../results")


def _q(arm, old=()):
    return ["qwen3_8b_tc_" + arm] + list(old) if old else [f"qwen3_8b_tc_{arm}" + ("" if s == 1 else f"_s{s}") for s in (1, 2, 3)]


def _g(arm):
    return [f"gemma3_12b_tc_{arm}" + ("" if s == 1 else f"_s{s}") for s in (1, 2, 3)]


def _new(bt, arm):
    return [f"{bt}_tc_{arm}_s{s}" for s in (1, 2, 3)]


ARMS = {   # key: (label, Qwen tags, Gemma tags)
    "base": ("base", ["qwen3_8b"], ["gemma3_12b"]),
    "action": ("action only", _q("action", ["qwen3_8b_tc_action_qwen3_8b_s2", "qwen3_8b_tc_action_qwen3_8b_s3"]), _g("action")),
    "wrapdiv": ("action, varied formats", _q("wrapdiv"), _g("wrapdiv")),
    "gmixgold": ("action + natural", _q("gmixgold"), _g("gmixgold")),
    "construct": ("belief only", _q("construct", ["qwen3_8b_tc_construct_qwen3_8b_s2", "qwen3_8b_tc_construct_qwen3_8b_s3"]), _g("construct")),
    "final": ("task-contrasted", ["qwen3_8b_tc_final", "qwen3_8b_tc_final_s2", "qwen3_8b_tc_final_s3"], _g("final")),
    "wrap3": ("without natural stories", ["qwen3_8b_tc_wrap3", "qwen3_8b_tc_wrap3_s2", "qwen3_8b_tc_wrap3_s3"],
              _new("gemma3_12b", "wrap3")),
    "wrap3fd": ("formats not shared", _new("qwen3_8b", "wrap3fd"), _new("gemma3_12b", "wrap3fd")),
    "wrap3sd": ("stories not shared", _new("qwen3_8b", "wrap3sd"), _new("gemma3_12b", "wrap3sd")),
}


def ff_tag(tag):
    """free-form / natural-narrative run name of a checkpoint tag"""
    return tag.replace("_qwen3_8b_s", "_s")


def _read(*names):
    out = ""
    for n in names:
        p = os.path.join(RES, n)
        if os.path.exists(p):
            t = open(p).read()
            out += "\n" + (t[t.index("# per-item numbers"):] if "# per-item numbers" in t else t)
    return out


F2 = _read("freeze2_test_2026-11-29.txt", "freeze2_r3_2026-12-06.txt")       # per-item numbers (analyze_freeze2.py)
J = _read("diag7_joint_tb_2026-12-05.txt", "diag7_joint_r3_2026-12-06.txt")   # selection accuracy (analyze_diag7_joint.py)
FF = _read("freeform_2026-12-05.txt", "freeform_r3_2026-12-06.txt")           # written answers (report_freeform.py)


def block(src, tag):
    m = re.search(rf"\n## {re.escape(tag)}\n(.*?)(?=\n## |\n# |\Z)", src, re.S)
    return m.group(1) if m else None


def m2(tag, metric):
    b = block(F2, tag)
    return float(re.search(rf"M2 {metric}\s+mean ([\d.]+)", b).group(1)) if b else None


def sel(tag, key="FB joint act+world all"):
    b = block(J, tag)
    m = re.search(rf"{re.escape(key)}\s+([\d.]+) \[([\d.]+),([\d.]+)\]", b) if b else None
    return tuple(float(m.group(i)) for i in (1, 2, 3)) if m else None


def written(tag, key="selection accuracy (act and both world) all"):
    b = block(FF, ff_tag(tag))
    m = re.search(rf"{re.escape(key)}\s+([\d.]+)(?: \[([\d.]+), ([\d.]+)\])?", b) if b else None
    return float(m.group(1)) if m else None
