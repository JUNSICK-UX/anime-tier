#!/usr/bin/env python3
"""Import CC0 Korean labels from Wikidata, preserving the existing catalog."""
import json, re, collections, urllib.parse, urllib.request, time
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"korean-titles.json"
QUERY="""SELECT DISTINCT ?item ?id ?label WHERE {
  ?item wdt:P4086 ?id; rdfs:label ?label .
  FILTER(LANG(?label) = "ko")
}"""
def get_rows():
    url="https://query.wikidata.org/sparql?"+urllib.parse.urlencode({"query":QUERY,"format":"json"})
    req=urllib.request.Request(url,headers={"User-Agent":"JUNSICK-UX/anime-tier title importer (https://github.com/JUNSICK-UX/anime-tier)","Accept":"application/sparql-results+json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=75) as r:
                return json.load(r)["results"]["bindings"]
        except Exception:
            if attempt==2: raise
            time.sleep(65)
def merge(data, rows):
    candidates=collections.defaultdict(set)
    for row in rows:
        id=row["id"]["value"]; title=row["label"]["value"].strip(); item=row["item"]["value"]
        if re.fullmatch(r"[1-9][0-9]*",id) and re.search(r"[가-힣]",title) and len(title)<=250 and re.fullmatch(r"https?://www.wikidata.org/entity/Q[0-9]+",item):
            candidates[id].add((title,item))
    entries=data["entries"]; before=len(entries); conflicts=0
    for id,vals in sorted(candidates.items(),key=lambda x:int(x[0])):
        if id in entries: continue
        if len(vals)!=1: conflicts+=1; continue
        title,item=next(iter(vals))
        entries[id]={"title":title,"aliases":[],"source":"wikidata","sourceUrl":item,"license":"CC0","verified":False}
    data["importReport"]={"source":"https://www.wikidata.org/wiki/Property:P4086","license":"CC0","retrievedAt":datetime.now(timezone.utc).isoformat(),"previous":before,"added":len(entries)-before,"total":len(entries),"ambiguousSkipped":conflicts,"target":5000}
    return data
def main():
    data=json.loads(PATH.read_text(encoding="utf-8"))
    before=dict(data["entries"])
    rows=get_rows()
    if not rows: raise RuntimeError("Empty source; refusing to modify catalog")
    merge(data,rows)
    assert all(data["entries"][k]==v for k,v in before.items())
    assert all(re.search(r"[가-힣]",v["title"]) for k,v in data["entries"].items() if k not in before)
    tmp=PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(PATH)
    print(json.dumps(data["importReport"],ensure_ascii=False))
if __name__=="__main__": main()
