#!/usr/bin/env python3
"""Generate duplicate candidates only; never remove or overwrite a record."""

import argparse, datetime, hashlib, json, re, unicodedata
from difflib import SequenceMatcher
from pathlib import Path


def norm(x):
    x=unicodedata.normalize("NFKD",str(x or "")).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+"," ",x).strip()


def ident(row,key): return norm(row.get(key))


def main():
    p=argparse.ArgumentParser(); p.add_argument("--records",required=True,type=Path); p.add_argument("--out",required=True,type=Path); p.add_argument("--fuzzy-threshold",type=float,default=.94); a=p.parse_args()
    rows=[]; ids=set()
    with a.records.open(encoding="utf-8") as h:
        for line in h:
            if not line.strip(): continue
            r=json.loads(line); rid=str(r.get("record_id") or "")
            if not rid or rid in ids: raise SystemExit(f"Missing or duplicate record_id: {rid}")
            ids.add(rid); rows.append(r)
    now=datetime.datetime.now(datetime.timezone.utc).isoformat(); out=[]
    for i,left in enumerate(rows):
        for right in rows[i+1:]:
            methods=[]
            for key,label in (("doi","doi"),("pmid","pmid"),("registry_id","registry_id")):
                if ident(left,key) and ident(left,key)==ident(right,key): methods.append(label)
            lt,rt=norm(left.get("title")),norm(right.get("title")); ly,ry=str(left.get("year") or ""),str(right.get("year") or "")
            score=SequenceMatcher(None,lt,rt).ratio() if lt and rt else 0
            if lt and lt==rt and ly==ry: methods.append("normalized_title_year")
            elif ly==ry and score>=a.fuzzy_threshold: methods.append("fuzzy_title_year")
            if not methods: continue
            pair="|".join(sorted([left["record_id"],right["record_id"]])); cid="DUP-"+hashlib.sha256(pair.encode()).hexdigest()[:16]
            out.append({"candidate_id":cid,"record_id_a":left["record_id"],"record_id_b":right["record_id"],"match_methods":methods,"match_score":round(max(score,1.0 if any(x in methods for x in ("doi","pmid","registry_id")) else score),6),"generated_at":now,"generator_version":"1.0"})
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out),encoding="utf-8")
    print(json.dumps({"records":len(rows),"candidate_pairs":len(out),"raw_records_removed":0},indent=2))


if __name__=="__main__": main()
