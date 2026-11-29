import shapefile, json, sys, urllib.request
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds, transform as wtransform
import numpy as np
from PIL import Image, ImageDraw

D="/downloads/motor-descoberta/dados"
r=shapefile.Reader(D+"/uc_cerrado/conservation_units_cerrado_biome.shp", encoding='latin1')
from shapely.geometry import shape
from shapely.ops import transform as stransform
esec=None
fields=[f[0] for f in r.fields[1:]]
for sr in r.iterShapeRecords():
    a=dict(zip(fields,sr.record))
    if "URUÇUÍ-UNA" in str(a.get("nome","")).upper():
        esec=stransform(lambda x,y,z=None:(y,x), shape(sr.shape.__geo_interface__))

def search(bbox, dt):
    a,b=dt.split("/")
    q={"collections":["sentinel-2-l2a"],"bbox":bbox,"datetime":a+"T00:00:00Z/"+b+"T23:59:59Z","limit":40}
    req=urllib.request.Request("https://earth-search.aws.element84.com/v1/search",
        data=json.dumps(q).encode(), headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        feats=json.load(resp)["features"]
    feats=[x for x in feats if x["properties"].get("eo:cloud_cover",99)<30]
    feats.sort(key=lambda x:x["properties"].get("eo:cloud_cover",99))
    return feats

def chip_overlay(feat, bbox, out, maxdim=1500):
    href=feat["assets"]["red"]["href"]
    with rasterio.open(href) as src:
        bb=transform_bounds("EPSG:4326", src.crs, *bbox)
        w=from_bounds(*bb, transform=src.transform).round_offsets().round_lengths()
        scale=max(1, int(max(w.width,w.height)//maxdim))
        oshape=(int(w.height//scale), int(w.width//scale))
        win_transform=src.window_transform(w) * rasterio.Affine.scale(scale,scale)
        crs=src.crs
        arrs=[]
        for b in ("red","green","blue"):
            with rasterio.open(feat["assets"][b]["href"]) as s2:
                arrs.append(s2.read(1, window=w, out_shape=oshape))
    a=np.stack(arrs).astype("float32"); a=np.clip(a/3000.0,0,1)**0.85
    img=Image.fromarray((a.transpose(1,2,0)*255).astype("uint8")).convert("RGB")
    dr=ImageDraw.Draw(img)
    # project ESEC boundary to pixels
    polys = esec.geoms if esec.geom_type=="MultiPolygon" else [esec]
    for p in polys:
        ring=list(p.exterior.coords)
        xs=[c[0] for c in ring]; ys=[c[1] for c in ring]
        utm=wtransform("EPSG:4326", crs, xs, ys)
        px=[(~win_transform)*(x,y) for x,y in zip(*utm)]
        dr.line(px, fill=(255,60,60), width=3)
    img.save(out)
    return img.size

bbox=[-45.16,-8.92,-44.89,-8.76]
for name,dt in [("antes","2024-06-01/2024-10-31"),("depois","2025-06-01/2025-10-31")]:
    f=search(bbox,dt)[0]
    sz=chip_overlay(f,bbox,f"/downloads/motor-descoberta/dossies/esec_norte_limite_{name}.png")
    print(name, f["properties"]["datetime"][:10], f["id"], sz, flush=True)
# pair
a=Image.open("/downloads/motor-descoberta/dossies/esec_norte_limite_antes.png")
b=Image.open("/downloads/motor-descoberta/dossies/esec_norte_limite_depois.png")
w,h=a.size; c=Image.new("RGB",(w*2+8,h),(15,15,15)); c.paste(a,(0,0)); c.paste(b,(w+8,0))
c.save("/downloads/motor-descoberta/dossies/esec_norte_limite_par.png"); print("par", c.size)
