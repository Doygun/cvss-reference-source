import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "makale" / "figures"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
B, O, G = "#2B6CB0", "#C05621", "#5B6775"
rows = lambda f: list(csv.DictReader(open(ROOT / "results" / f, encoding="utf8")))

cap = rows("rev/capacity_curve_10k.csv")
fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.6), sharey=True)
for a, ref, c in zip(ax, ("publisher", "nist"), (O, B)):
    r = [x for x in cap if x["reference"] == ref]
    k = [100*float(x["capacity_fraction"]) for x in r]
    v = lambda n: [100*float(x[n]) for x in r]
    a.fill_between(k, v("cluster_low"), v("cluster_high"), color=c, alpha=.18, lw=0)
    a.plot(k, v("difference"), "o-", color=c, ms=3.5, lw=1.6)
    a.axhline(0, color=G, lw=.8, ls="--")
    for b in (6370, 7255):
        a.axvline(100*b/12876, color=G, lw=.7, ls=":")
    a.set_title(("Publisher" if ref == "publisher" else "NIST") + " reference", fontsize=10)
    a.set_xlabel("Review budget (% of CVEs)")
ax[0].set_ylabel("Miss rate, Phi $-$ LR (pp)")
fig.tight_layout(); fig.savefig(OUT/"fig2_budget.png", dpi=220); plt.close(fig)

names = dict(attack_vector="Attack vector", attack_complexity="Attack complexity", privileges_required="Privileges required",
             user_interaction="User interaction", scope="Scope", confidentiality="Confidentiality", integrity="Integrity", availability="Availability")
c = sorted(((int(x["gap_change_correct_count"]), names[x["component_group"]]) for x in rows("component_groups.csv") if x["component_group"] in names))
fig, a = plt.subplots(figsize=(5.8, 2.7))
bars = a.barh([x[1] for x in c], [x[0] for x in c], color=[B if x[0] > 0 else O for x in c])
a.bar_label(bars, fmt="%+d", padding=3, fontsize=8); a.axvline(0, color=G, lw=.8); a.set_xlim(-50, 190)
a.set_xlabel("Net contribution, Phi $-$ LR (correct predictions)"); fig.tight_layout(); fig.savefig(OUT/"fig3_components.png", dpi=220); plt.close(fig)

cur = rows("paired_curve.csv")
fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.6))
for a, m, t in zip(ax, ("accuracy", "high_miss_rate"), ("Severity agreement", "High/Critical miss rate")):
    r = [x for x in cur if x["metric"] == m]
    v = lambda n: [100*float(x[n]) for x in r]
    a.fill_between(v("nist_weight"), v("cluster_low"), v("cluster_high"), color=B, alpha=.18, lw=0)
    a.plot(v("nist_weight"), v("B_minus_A"), color=B, lw=1.6); a.axhline(0, color=G, lw=.8, ls="--")
    a.set_title(t, fontsize=10); a.set_xlabel("NIST reference weight (%)")
ax[0].set_ylabel("Phi $-$ LR (pp)"); fig.tight_layout(); fig.savefig(OUT/"figB1_weight.png", dpi=220)

import numpy as np
T = ["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
M = np.zeros((5, 5), int)
for x in rows("paired_cases.csv"):
    M[T.index(x["publisher_tier"]), T.index(x["nist_tier"])] += 1
M = M[:, 1:]
up = sum(M[i, j] for i in range(5) for j in range(4) if j+1 > i)
down = sum(M[i, j] for i in range(5) for j in range(4) if j+1 < i)
print("NIST higher", up, "lower", down, "total", M.sum())
fig, a = plt.subplots(figsize=(4.6, 3.0))
a.imshow(M, cmap="Blues", aspect="auto", vmax=M.max())
for i in range(5):
    for j in range(4):
        a.text(j, i, f"{M[i, j]:,}", ha="center", va="center", fontsize=8.5, color="white" if M[i, j] > 2200 else "#1A202C")
        if i == j+1:
            a.add_patch(plt.Rectangle((j-.5, i-.5), 1, 1, fill=False, ec=O, lw=1.8))
a.set_xticks(range(4), [t.title() for t in T[1:]]); a.set_yticks(range(5), [t.title() for t in T])
a.set_xlabel("NIST class"); a.set_ylabel("Publisher class"); a.spines[:].set_visible(False)
fig.tight_layout(); fig.savefig(OUT/"fig_classes.png", dpi=220)

d = rows("rev/E2021_2025/colab/deneyA.csv")
nm = [("trained_publisher", "LR, publisher labels"), ("trained_nist", "LR, NIST labels"), ("Phi-3.5-mini-instruct", "Phi-3.5-mini-instruct"),
      ("Qwen2.5-7B-Instruct", "Qwen2.5-7B"), ("Qwen3-8B", "Qwen3-8B"), ("phi-4", "phi-4")]
fig, a = plt.subplots(figsize=(6.0, 2.9))
for s, dy, c, mk, lab in (("test2026", -.14, B, "o", "All records"), ("test2026-VulDB", .14, O, "s", "Without VulDB")):
    for i, (k, _) in enumerate(nm):
        x = next(r for r in d if r["kume"] == s and r["model"] == k)
        v, l, u = (float(x["fark_icerik"+z]) for z in ("", "_alt", "_ust"))
        a.errorbar(v, i+dy, xerr=[[v-l], [u-v]], fmt=mk, color=c, ms=4.5, lw=1.4, capsize=2, label=lab if i == 0 else None)
        if s == "test2026-VulDB":
            a.text(u+.3, i+dy, f"{v:.2f}", va="center", fontsize=7, color=c)
a.axvline(0, color=G, lw=.8, ls="--"); a.axhline(1.5, color=G, lw=.5, ls=":"); a.set_yticks(range(6), [n for _, n in nm]); a.invert_yaxis()
a.text(27.6, 1.4, "Trained on our labels", ha="right", va="bottom", fontsize=7.5, color=G); a.text(27.6, 1.6, "Zero-shot", ha="right", va="top", fontsize=7.5, color=G)
a.set_xlim(-9, 28); a.set_xlabel("Content gap, NIST $-$ publisher (pp, 95% CI)"); a.legend(frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1, 1), ncol=2)
fig.tight_layout(); fig.savefig(OUT/"fig6_content_gap.png", dpi=220)

pi = lambda f: {r["cohort"]: r for r in rows(f)}
ps = [r for r in rows("review/publisher_sensitivity.csv") if r["cohort"] == "paired_cases.csv"]
iv = lambda r: (100*(float(r["n_gap"])-float(r["p_gap"])), 100*float(r["interaction_low"]), 100*float(r["interaction_high"]))
lr = lambda f: (lambda r: (100*float(r["interaction"]), 100*float(r["cluster_low"]), 100*float(r["cluster_high"])))(pi(f)["temporal_cases.csv"])
enc = lambda f: {r["kodlayici"]: (float(r["etk"]), float(r["etk_alt"]), float(r["etk_ust"])) for r in rows(f) if r["kume"] == "tum"}
EN, E4 = enc("rev/E2021_2025/colab/deneyB.csv"), enc("colab/deneyB.csv")
RP = {r["model"]: (float(r["interaction"]), float(r["low"]), float(r["high"])) for r in rows("rev/E2021_2025/replication/replication_encoders.csv")}
K = [("roberta-base", "RoBERTa"), ("SecureBERT", "SecureBERT"), ("ModernBERT-base", "ModernBERT")]
groups = [("2024 IDs, Phi $-$ LR", [("All records", iv(ps[0]), B), ("Without VulDB", iv(ps[1]), O)]),
          ("2026, trained on 46,748 CVEs", [("LR", lr("rev/E2021_2025/review/paired_interaction.csv"), B)] + [(n, EN[k], B) for k, n in K]),
          ("2026, trained on 11,096 CVEs", [("LR", lr("review/paired_interaction.csv"), O)] + [(n, E4[k], O) for k, n in K]),
          ("Oct$-$Nov 2026 replication, 625 CVEs", [("LR", RP["LR"], O)] + [(n, RP[k], O) for k, n in K])]

fig, a = plt.subplots(figsize=(6.0, 5.0)); y = 0; ticks, labels = [], []
for gi, (title, items) in enumerate(groups):
    if gi: a.axhline(y - .6, color=G, lw=.5, ls=":")
    a.text(.015, y, title, transform=a.get_yaxis_transform(), fontsize=8, color=G, ha="left", va="center", fontweight="bold", zorder=5, bbox=dict(fc="white", ec="none", pad=1.5)); y += 1
    for name, (v, l, u), c in items:
        a.errorbar(v, y, xerr=[[v-l], [u-v]], fmt="o", color=c, ms=4.5, lw=1.4, capsize=2)
        a.text(u+.8, y, f"{v:.2f}", va="center", fontsize=7, color=c); ticks.append(y); labels.append(name); y += 1
    y += .2
a.axvline(0, color=G, lw=.8, ls="--"); a.set_yticks(ticks, labels); a.set_ylim(y-.5, -.7)
a.set_xlim(-12.5, 66); a.set_xlabel("Interaction (pp, 95% CI)")
a.legend(handles=[plt.Line2D([], [], color=B, marker="o", lw=1.4, label="Main analysis"), plt.Line2D([], [], color=O, marker="o", lw=1.4, label="Sensitivity and replication")],
         frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1, 1), ncol=2)
fig.tight_layout(); fig.savefig(OUT/"fig5_interaction.png", dpi=220)
