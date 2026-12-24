"""Independent CUR/RIFF directory and native loading checks for the ten samples."""
import json
from pathlib import Path
from struct import unpack_from

from PySide6.QtGui import QImage
from cursors import load, geometry, destroy

ROOT = Path(__file__).resolve().parent


def verify(test, label):
    if not test:
        raise ValueError(label)


def chunks(data):
    i = 0
    while i < len(data):
        tag, size = unpack_from("<4sI", data, i)
        i += 8
        verify(i+size <= len(data), "Truncated RIFF chunk")
        yield tag, data[i:i+size]
        i += size + size%2
    verify(i == len(data), "RIFF padding")


def frames(data, count, ticks):
    if count==1:
        return [data]
    riff, = chunks(data)
    verify(riff[0]==b"RIFF" and riff[1][:4]==b"ACON", "ANI format")
    header, listing = chunks(riff[1][4:])
    verify(header[0]==b"anih" and unpack_from("<9I",header[1])==
           (36,count,count,0,0,32,1,ticks,1),"ANI timing")
    verify(listing[0]==b"LIST" and listing[1][:4]==b"fram","Missing frames")
    icons = list(chunks(listing[1][4:]))
    verify(len(icons)==count and all(t==b"icon" for t,_ in icons), "ANI count")
    return [frame for _,frame in icons]


def read_cur(data, n, point):
    hdr = unpack_from("<HHHBBBBHHII",data)
    verify(hdr==(0,2,1,n,n,0,0,*point,len(data)-22,22),"CUR size or hotspot")
    verify(unpack_from("<IiiHHI",data,22)==(40,n,2*n,1,32,0),"CUR bitmap header")
    size = 4*n*n
    verify(len(data)==62+size+4*((n+31)//32)*n, "CUR bitmap length")
    im = QImage(data[62:62+size], n, n, n*4, QImage.Format.Format_ARGB32)
    verify(im.pixelColor(point[0],n-1-point[1]).alpha()>0, "Transparent hotspot")
    return im.flipped()


def check(root=ROOT/"assets"):
    cfg=json.loads((ROOT/"theme/tide.json").read_text("utf8"))
    report=[]
    for index,n in enumerate(cfg["sizes"]):
        for role,spec in cfg["roles"].items():
            count,ticks=spec.get("frames",1),spec.get("ticks",0)
            point=spec["hotspots"][index]
            path=root / (f"{role}-{n}."+("ani" if count>1 else "cur"))
            data=frames(path.read_bytes(),count,ticks)
            verify(len(set(data))==count,"Repeated frame")
            images=[read_cur(f,n,point) for f in data]
            preview=QImage(str(path.with_suffix(".png"))).convertToFormat(QImage.Format.Format_ARGB32)
            verify(preview==images[0],"Preview mismatch: "+path.name)
            if count>1:
                base=QImage(str(root / f"arrow-a-{n}.png")).convertToFormat(QImage.Format.Format_ARGB32)
                for frame in images:
                    for x in range(n):
                        for y in range(n):
                            if x < n*19//32 or y >= (n*13+31)//32:
                                verify(frame.pixel(x,y)==base.pixel(x,y),"Arrow movement")
            h=load(path,n)
            try:
                dims=geometry(h)
                verify(dims==(n,n,*point),"Win32 geometry")
            finally:
                destroy(h)
            report.append(dict(file=path.name,width=n,hotspot=point,frames=count,
                               ticks_per_frame=ticks,win32=list(dims),status="pass"))
    verify(len(report)==10,"Expected ten files")
    return report


if __name__=="__main__":
    results=check()
    (ROOT/"docs"/"win32_validation_v1.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf8")
    print("Verified",len(results),"resources,",sum(row["frames"] for row in results),"frames")
