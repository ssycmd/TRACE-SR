#!/usr/bin/env python3
"""Validate PRISMA 2020 dual-pathway counts and generate Mermaid/SVG outputs."""

import argparse, html, json, textwrap
from pathlib import Path


def box(x,y,w,h,text):
    lines=[]
    for para in text.split("\n"): lines.extend(textwrap.wrap(para,width=max(18,int(w/8))) or [""])
    start=y+h/2-(len(lines)-1)*9
    spans="".join(f'<tspan x="{x+w/2}" y="{start+i*18}">{html.escape(line)}</tspan>' for i,line in enumerate(lines))
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="white" stroke="#222" stroke-width="2"/><text text-anchor="middle" font-family="Arial" font-size="14">{spans}</text>'


def arrow(x1,y1,x2,y2): return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#222" stroke-width="2" marker-end="url(#a)"/>'


def pathway_errors(pathway,name,identified=None):
    errors=[]
    if identified is not None:
        screened=identified-pathway["duplicates_removed"]-pathway["automation_removed"]-pathway["other_removed_before_screening"]
        if screened!=pathway["records_screened"]: errors.append(f"{name}: records_screened expected {screened}, found {pathway['records_screened']}")
        if pathway["records_screened"]-pathway["records_excluded"]!=pathway["reports_sought"]: errors.append(f"{name}: screened - excluded must equal reports_sought")
    if pathway["reports_sought"]-pathway["reports_not_retrieved"]!=pathway["reports_assessed"]: errors.append(f"{name}: sought - not_retrieved must equal assessed")
    exclusions=sum(pathway["fulltext_exclusion_reasons"].values())
    if pathway["reports_assessed"]-exclusions!=pathway["reports_included"]: errors.append(f"{name}: assessed - exclusions must equal reports_included")
    return errors,exclusions


def main():
    p=argparse.ArgumentParser(); p.add_argument("--state",required=True,type=Path); p.add_argument("--out-dir",required=True,type=Path); a=p.parse_args(); d=json.loads(a.state.read_text(encoding="utf-8")); db=d["databases_registers"]; other=d["other_methods"]
    db_identified=db["database_records"]+db["register_records"]; other_identified=sum(other["source_counts"].values())
    errors,db_excluded=pathway_errors(db,"databases_registers",db_identified); more,other_excluded=pathway_errors(other,"other_methods"); errors.extend(more)
    if other_identified!=other["reports_sought"]: errors.append("other_methods: identified source counts must equal reports_sought")
    expected_reports=db["reports_included"]+other["reports_included"]
    if expected_reports!=d["total_reports_included"]: errors.append(f"total_reports_included expected {expected_reports}")
    if d["total_studies_included"]>d["total_reports_included"]: errors.append("total_studies_included cannot exceed total_reports_included")
    a.out_dir.mkdir(parents=True,exist_ok=True); audit={"database_register_records_identified":db_identified,"other_method_records_identified":other_identified,"database_pathway_fulltext_exclusions":db_excluded,"other_pathway_fulltext_exclusions":other_excluded,"errors":errors,"prisma_generation_allowed":not errors}
    (a.out_dir/"prisma_validation.json").write_text(json.dumps(audit,indent=2)+"\n",encoding="utf-8")
    if errors: print(json.dumps(audit,indent=2)); return 2
    source_text="\n".join(f"{k}: {v}" for k,v in other["source_counts"].items()) or "None: 0"
    main_boxes=[f"Records identified\nDatabases: {db['database_records']}\nRegisters: {db['register_records']}",f"Records screened\n(n = {db['records_screened']})",f"Reports sought\n(n = {db['reports_sought']})",f"Reports assessed\n(n = {db['reports_assessed']})"]
    other_boxes=[f"Records identified by other methods\n{source_text}",f"Reports sought\n(n = {other['reports_sought']})",f"Reports assessed\n(n = {other['reports_assessed']})"]
    db_side=[f"Removed before screening\nDuplicates: {db['duplicates_removed']}\nAutomation: {db['automation_removed']}\nOther: {db['other_removed_before_screening']}",f"Records excluded\n(n = {db['records_excluded']})",f"Reports not retrieved\n(n = {db['reports_not_retrieved']})","Full-text reports excluded\n"+"\n".join(f"{k}: {v}" for k,v in db["fulltext_exclusion_reasons"].items())]
    other_side=[f"Reports not retrieved\n(n = {other['reports_not_retrieved']})","Full-text reports excluded\n"+"\n".join(f"{k}: {v}" for k,v in other["fulltext_exclusion_reasons"].items())]
    final_box=f"Studies included\n(n = {d['total_studies_included']})\nReports included: {d['total_reports_included']}"
    br=lambda value:value.replace("\n","<br/>")
    mermaid=["flowchart TD",f'D0["{br(main_boxes[0])}"] --> D1["{br(main_boxes[1])}"] --> D2["{br(main_boxes[2])}"] --> D3["{br(main_boxes[3])}"] --> I["{br(final_box)}"]',f'O0["{br(other_boxes[0])}"] --> O1["{br(other_boxes[1])}"] --> O2["{br(other_boxes[2])}"] --> I',f'D0 --> DX0["{br(db_side[0])}"]',f'D1 --> DX1["{br(db_side[1])}"]',f'D2 --> DX2["{br(db_side[2])}"]',f'D3 --> DX3["{br(db_side[3])}"]',f'O1 --> OX1["{br(other_side[0])}"]',f'O2 --> OX2["{br(other_side[1])}"]']
    (a.out_dir/"prisma_flow.mmd").write_text("\n".join(mermaid)+"\n",encoding="utf-8")
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1020" viewBox="0 0 1600 1020">','<defs><marker id="a" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto"><polygon points="0 0,10 3.5,0 7" fill="#222"/></marker></defs>',f'<text x="800" y="35" text-anchor="middle" font-family="Arial" font-size="22" font-weight="bold">{html.escape(d["review_title"])}</text>']
    ys=[70,230,390,550]
    for y,t in zip(ys,main_boxes): svg.append(box(40,y,420,115,t))
    for i in range(3): svg.append(arrow(250,ys[i]+115,250,ys[i+1]))
    db_side_heights=[130,90,90,180]
    for y,h,t in zip(ys,db_side_heights,db_side): svg.append(box(500,y,300,h,t)); svg.append(arrow(460,y+57,500,y+57))
    oys=[70,310,550]
    for y,t in zip(oys,other_boxes): svg.append(box(860,y,420,145,t))
    for i in range(2): svg.append(arrow(1070,oys[i]+145,1070,oys[i+1]))
    for y,h,t in ((310,90,other_side[0]),(550,180,other_side[1])): svg.append(box(1320,y,240,h,t)); svg.append(arrow(1280,y+h/2,1320,y+h/2))
    svg.append(box(590,860,420,100,final_box)); svg.append(arrow(250,665,700,860)); svg.append(arrow(1070,695,900,860)); svg.append('</svg>')
    (a.out_dir/"prisma_flow.svg").write_text("\n".join(svg),encoding="utf-8"); (a.out_dir/"prisma_counts.json").write_text(json.dumps(d,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(audit,indent=2)); return 0
if __name__=="__main__": raise SystemExit(main())
