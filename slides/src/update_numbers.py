"""Put the final LightGBM numbers into a deck the team has already edited, keeping every edit of theirs.

  python update_numbers.py EDITED.pptx PROV.pptx FINAL.pptx OUT.pptx

PROV  = the deck the team started from (build2.js with PROVISIONAL=1 and the provisional results; commit e23e8d9)
FINAL = the same build2.js with the aligned results
Shapes are matched by name (pptxgenjs objectName: unique, and the same in PROV and FINAL); slides by the named shapes
they hold; placeholders (kicker, title) by their position on the matched slide.
A text box, table cell, chart, picture or note is replaced only where the edited deck still holds exactly what PROV
had there, i.e. the team has not touched it. Everything that differs from PROV and would change in FINAL is listed in
OUT.report.txt for a manual check instead of being overwritten.
"""
import copy
import sys

from pptx import Presentation

EDITED, PROV, FINAL, OUT = sys.argv[1:5]
ed, pv, fn = Presentation(EDITED), Presentation(PROV), Presentation(FINAL)
report, done = [], {"text": 0, "cell": 0, "chart": 0, "picture": 0, "note": 0, "placeholder": 0}
MARK = "【暫存數字"


def named(prs):
    m = {}
    for si, sl in enumerate(prs.slides):
        for sh in sl.shapes:
            if not sh.is_placeholder:
                m[sh.name] = (si, sh)
    return m


P, F = named(pv), named(fn)


def set_text(sh, src):
    """Copy the paragraphs / runs text of src into sh, keeping sh's formatting where the structure matches."""
    dp, sp = sh.text_frame.paragraphs, src.text_frame.paragraphs
    if len(dp) == len(sp) and all(len(a.runs) == len(b.runs) for a, b in zip(dp, sp)):
        for a, b in zip(dp, sp):
            for ra, rb in zip(a.runs, b.runs):
                ra.text = rb.text
    else:
        sh.text_frame._txBody.getparent().replace(sh.text_frame._txBody, copy.deepcopy(src.text_frame._txBody))


def chart_values(ch):
    return [(s.name, tuple(s.values)) for p in ch.plots for s in p.series]


def where(si, sh):
    return f"slide {si + 1} · {sh.name}"


slide_map = {}  # edited slide index -> PROV slide index
for ei, sl in enumerate(ed.slides):
    for sh in sl.shapes:
        if not sh.is_placeholder and sh.name in P:
            pi, psh = P[sh.name]
            fsh = F.get(sh.name, (None, None))[1]
            if fsh is None:
                continue
            slide_map.setdefault(ei, pi)
            if sh.has_text_frame and psh.has_text_frame:
                if psh.text_frame.text == fsh.text_frame.text:
                    continue
                if sh.text_frame.text == psh.text_frame.text:
                    set_text(sh, fsh); done["text"] += 1
                else:
                    report.append(f"{where(ei, sh)}: text edited by the team, please update by hand\n   now:   {sh.text_frame.text!r}\n   final: {fsh.text_frame.text!r}")
            elif getattr(sh, "has_table", False) and sh.has_table:
                pt, ft, et = psh.table, fsh.table, sh.table
                for r in range(min(len(et.rows), len(pt.rows), len(ft.rows))):
                    for c in range(min(len(et.columns), len(pt.columns), len(ft.columns))):
                        a, b, e = pt.cell(r, c), ft.cell(r, c), et.cell(r, c)
                        if a.text == b.text:
                            continue
                        if e.text == a.text:
                            set_text(e, b); done["cell"] += 1
                        else:
                            report.append(f"{where(ei, sh)} cell ({r},{c}): edited, final {b.text!r} (now {e.text!r})")
            elif getattr(sh, "has_chart", False) and sh.has_chart:
                if chart_values(psh.chart) == chart_values(fsh.chart):
                    continue
                if chart_values(sh.chart) == chart_values(psh.chart):
                    cp, fp = sh.chart.part, fsh.chart.part
                    cp._element = copy.deepcopy(fp._element)
                    if fp.chart_workbook.xlsx_part is not None and cp.chart_workbook.xlsx_part is not None:
                        cp.chart_workbook.xlsx_part._blob = fp.chart_workbook.xlsx_part.blob
                    done["chart"] += 1
                else:
                    report.append(f"{where(ei, sh)}: chart data edited by the team, final data not applied")
            elif sh.shape_type == 13 and psh.shape_type == 13:  # picture
                if psh.image.blob == fsh.image.blob:
                    continue
                if sh.image.blob == psh.image.blob:
                    rid = sh._element.blipFill.blip.rEmbed
                    sl.part.related_part(rid)._blob = fsh.image.blob
                    done["picture"] += 1
                else:
                    report.append(f"{where(ei, sh)}: picture replaced by the team, new screenshot not applied")

# placeholders (kicker / title) and notes on matched slides
for ei, pi in slide_map.items():
    es, ps, fs = ed.slides[ei], pv.slides[pi], fn.slides[pi]
    eph = [s for s in es.shapes if s.is_placeholder]
    pph = [s for s in ps.shapes if s.is_placeholder]
    fph = [s for s in fs.shapes if s.is_placeholder]
    for e, p, f in zip(eph, pph, fph):
        if p.text_frame.text == f.text_frame.text:
            continue
        if e.text_frame.text == p.text_frame.text:
            set_text(e, f); done["placeholder"] += 1
        else:
            report.append(f"slide {ei + 1} title/kicker edited by the team\n   now:   {e.text_frame.text!r}\n   final: {f.text_frame.text!r}")
    if es.has_notes_slide and ps.has_notes_slide and fs.has_notes_slide:
        en, pn, fnn = es.notes_slide.notes_text_frame, ps.notes_slide.notes_text_frame, fs.notes_slide.notes_text_frame
        if en.text == pn.text and pn.text != fnn.text:
            en.text = fnn.text; done["note"] += 1
        elif en.text.startswith(MARK):
            en.text = en.text.split("\n", 1)[1] if "\n" in en.text else ""
            done["note"] += 1

ed.save(OUT)
rep = [f"updated: {done}", f"slides matched: {len(slide_map)} of {len(ed.slides)}", ""] + (report or ["nothing to check by hand"])
open(OUT + ".report.txt", "w", encoding="utf-8").write("\n".join(rep))
print("\n".join(rep[:2]), f"\n{len(report)} item(s) to check by hand -> {OUT}.report.txt")
