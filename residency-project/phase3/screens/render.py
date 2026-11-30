"""Render captured terminal transcripts (and the config) as HTML pages
for screenshots. Text is shown verbatim; nothing is edited."""
import html
import re

TERM = """<!doctype html><html><head><meta charset="utf-8"><title>{t}</title>
<style>body{{margin:0;background:#c9ccd1;font-family:Menlo,Consolas,monospace}}
.win{{margin:14px;border-radius:8px;overflow:hidden;box-shadow:0 2px 8px #0005}}
.bar{{background:#e3e3e3;color:#333;font:12px -apple-system,sans-serif;
padding:6px 10px 6px 80px;text-align:center;position:relative}}
.dots{{position:absolute;left:10px;top:7px}}
.dots i{{display:inline-block;width:11px;height:11px;border-radius:50%;
margin-right:6px}}
pre{{margin:0;background:#1e1e1e;color:#d4d4d4;padding:10px 12px;
font-size:{fs}px;line-height:1.35;white-space:pre-wrap;word-break:break-all}}
.p{{color:#6fd36f}} .ln{{color:#777}}</style></head><body><div class="win">
<div class="bar"><span class="dots"><i style="background:#ff5f57"></i>
<i style="background:#febc2e"></i><i style="background:#28c840"></i></span>
{t}</div><pre>{body}</pre></div></body></html>"""


def term(name, title, fs=12):
    out = []
    for line in open(f"{name}.txt").read().rstrip("\n").split("\n"):
        e = html.escape(line)
        if line.startswith("root@9c69c3bde160:/gem5#"):
            e = '<span class="p">root@9c69c3bde160:/gem5#</span>' + e[24:]
        out.append(e)
    open(f"{name}.html", "w").write(
        TERM.format(t=title, body="\n".join(out), fs=fs))


term("s1_environment", "Docker container: ghcr.io/gem5/ubuntu-24.04_all-dependencies:v26-0", 11)
term("s3_compile", "Cross-compiling workloads and native reference run", 9)
term("s4_single_run", "Single gem5 simulation launch (O2, KWS, 200 MHz)", 8.5)
term("s5_matrix", "Full 18-run PD3 simulation matrix", 9.5)
term("s6_stats", "Raw gem5 stats.txt excerpts (baseline vs DRAM power-down)", 9.5)
term("s7_parse", "Parsing stats.txt into results.csv (summarize.py)", 10.5)
term("s8_charts", "Generating charts (make_charts.py)", 11)

# Config: show the PD3-relevant region with real line numbers.
src = open("../kws_lowpower.py").read().split("\n")
keep, gap = [], False
for i, line in enumerate(src, 1):
    if 54 <= i <= 58 or 61 <= i <= 64 or 121 <= i <= 145 or 167 <= i <= 171:
        keep.append(f'<span class="ln">{i:4d}</span>  {html.escape(line)}')
        gap = False
    elif keep and not gap:
        keep.append('<span class="ln">   ⋮</span>')
        gap = True
open("s2_config.html", "w").write(TERM.format(
    t="residency_project/d3/kws_lowpower.py (DVFS, gating, DRAM power-down)",
    body="\n".join(keep), fs=9.5))
print("ok")
