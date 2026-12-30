"""Build the three licensed chronological benchmark series from official UCI archives.

Raw archives are not redistributed. The three derived timestamp/value files
retain the original units and missing PM2.5 entries (blank).
"""
import argparse,csv,hashlib,io,json,zipfile
from pathlib import Path
from datetime import datetime,timedelta
import urllib.request

SOURCES={
 "energy":{"url":"https://archive.ics.uci.edu/static/public/374/appliances%2Benergy%2Bprediction.zip","doi":"https://doi.org/10.24432/C5VC8G","citation":"Candanedo, L. (2017). Appliances Energy Prediction. UCI Machine Learning Repository."},
 "bike":{"url":"https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip","doi":"https://doi.org/10.24432/C5W894","citation":"Fanaee-T, H. (2013). Bike Sharing. UCI Machine Learning Repository."},
 "beijing":{"url":"https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip","doi":"https://doi.org/10.24432/C5RK5G","citation":"Chen, S. (2017). Beijing Multi-Site Air Quality. UCI Machine Learning Repository."}
}

def prepare(archives:Path,out:Path):
    out.mkdir(parents=True,exist_ok=True)
    manifest={}
    for key,source in SOURCES.items():
        path=archives/(("appliances" if key=="energy" else key)+".zip")
        if not path.exists():
            archives.mkdir(parents=True,exist_ok=True)
            with urllib.request.urlopen(source["url"],timeout=60) as response:
                path.write_bytes(response.read())
        raw=path.read_bytes()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if key=="energy":
                content=z.read("energydata_complete.csv").decode("utf-8-sig")
                rows=[(r["date"],r["Appliances"]) for r in csv.DictReader(io.StringIO(content))]
                unit="Wh"; column="Appliances"; interval=600
            elif key=="bike":
                content=z.read(next(n for n in z.namelist() if n.endswith("hour.csv"))).decode("utf-8-sig")
                indexed={}
                for r in csv.DictReader(io.StringIO(content)):
                    t=datetime.fromisoformat(r["dteday"])+timedelta(hours=int(r["hr"]))
                    if t in indexed:raise ValueError("Duplicate bike timestamp")
                    indexed[t]=r["cnt"]
                first,last=min(indexed),max(indexed); step=timedelta(hours=1)
                # Reconstruct the expected hourly grid; absent rows remain blank.
                rows=[((first+i*step).isoformat(" "),indexed.get(first+i*step,"")) for i in range((last-first)//step+1)]
                unit=" rentals/hour";column="cnt";interval=3600
            else:
                inner=next(n for n in z.namelist() if n.startswith("PRSA2017") and n.endswith(".zip"))
                with zipfile.ZipFile(io.BytesIO(z.read(inner))) as q:
                    name=next(n for n in q.namelist() if "Aotizhongxin" in n and n.endswith(".csv"))
                    content=q.read(name).decode("utf-8-sig")
                rows=[(datetime(int(r["year"]),int(r["month"]),int(r["day"]),int(r["hour"])).isoformat(" "),
                       "" if r["PM2.5"] in ("NA","") else r["PM2.5"]) for r in csv.DictReader(io.StringIO(content))]
                unit="ug/m3";column="Aotizhongxin: PM2.5";interval=3600
        stamps=[datetime.fromisoformat(x[0]) for x in rows]
        if any((b-a).total_seconds()!=interval for a,b in zip(stamps,stamps[1:])):
            raise ValueError("Non-contiguous or duplicate timestamps")
        target=out/(key+".csv")
        with target.open("w",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(["timestamp","value"]);w.writerows(rows)
        manifest[key]={**source,"license":"CC BY 4.0","column":column,"unit":unit,"cadence_seconds":interval,
          "samples":len(rows),"missing":sum(v=="" for _,v in rows),"first":rows[0][0],"last":rows[-1][0],
          "archive_sha256":hashlib.sha256(raw).hexdigest(),"derived_sha256":hashlib.sha256(target.read_bytes()).hexdigest()}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--archives",type=Path,default=Path("/tmp/type2-data"));p.add_argument("--out",type=Path,default=Path("data"))
    a=p.parse_args();print(json.dumps(prepare(a.archives,a.out),indent=2))
