#!/usr/bin/env python3
"""Build separate ODbL/DbCL Korean synonym index from anime-offline-database."""
import json,re,urllib.request,collections,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
URL="https://github.com/manami-project/anime-offline-database/releases/latest/download/anime-offline-database-minified.json"
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"JUNSICK-UX/anime-tier"}),timeout=90) as r:return r.read()
data=json.loads(get(URL))
license=data.get("license",{})
if "ODbL" not in license.get("name","") or "DbCL" not in license.get("name",""):raise RuntimeError("Unexpected source license")
base=json.loads((ROOT/"korean-titles.json").read_text(encoding="utf-8"))["entries"]
candidates=collections.defaultdict(set)
row_counts=collections.Counter()
primary={}
for row in data["data"]:
    ids={m.group(1) for s in row.get("sources",[]) if (m:=re.fullmatch(r"https?://myanimelist\.net/anime/([1-9][0-9]*)/?",s))}
    if len(ids)!=1:continue
    id=next(iter(ids))
    row_counts[id]+=1
    if re.search(r"[가-힣]",row.get("title","")):primary[id]=row["title"]
    for title in [row.get("title",""),*row.get("synonyms",[])]:
        title=unicodedata.normalize("NFC",title).strip()
        if re.search(r"[가-힣]",title) and not re.search(r"[ぁ-ゖァ-ヺ一-龯]",title) and 1<=len(title)<=250:candidates[id].add(title)
entries={}
for id,labels in sorted(candidates.items(),key=lambda x:int(x[0])):
    if id in base:continue
    # Distinct Korean aliases may be ambiguous. Only accept a single candidate.
    if row_counts[id]!=1:continue
    ordered=sorted(labels,key=lambda t:(len(t),t))
    title=primary.get(id) if primary.get(id) in labels else ordered[0]
    entries[id]={"title":title,"aliases":[t for t in ordered if t!=title],"source":"anime-offline-database","verified":False}
out={"schema":1,"source":URL,"attribution":"manami-project/anime-offline-database","license":license,"lastUpdate":data.get("lastUpdate"),"entries":entries}
(ROOT/"korean-titles-open.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"added":len(entries),"total":len(base)+len(entries)},ensure_ascii=False))
