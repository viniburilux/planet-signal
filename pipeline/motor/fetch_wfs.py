import urllib.request, urllib.parse, json, sys, time, os

BASE="https://terrabrasilis.dpi.inpe.br/geoserver/{ws}/wfs"
def fetch(ws, layer, props, cql, out, pagesize=5000):
    all_feats=[]; start=0
    while True:
        q={"service":"WFS","version":"2.0.0","request":"GetFeature","typeName":f"{ws}:{layer}",
           "outputFormat":"application/json","count":str(pagesize),"startIndex":str(start)}
        if props: q["propertyName"]=",".join(props)
        if cql: q["CQL_FILTER"]=cql
        url=BASE.format(ws=ws)+"?"+urllib.parse.urlencode(q)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=100) as r:
                    data=json.load(r)
                break
            except Exception as e:
                print("retry", attempt, e, flush=True); time.sleep(5)
        else:
            print("FAILED", out); return
        feats=data.get("features",[])
        all_feats.extend(feats)
        print(out, "page", start, "+", len(feats), "total", len(all_feats), flush=True)
        if len(feats)<pagesize: break
        start+=pagesize
    with open(out,"w") as f:
        json.dump({"type":"FeatureCollection","features":all_feats}, f)
    print("SAVED", out, len(all_feats), flush=True)

jobs=json.load(open(sys.argv[1]))
for j in jobs: fetch(**j)
print("ALL DONE", flush=True)
