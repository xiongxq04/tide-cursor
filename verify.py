"""Independent CUR/RIFF directory and native loading checks for generated resources."""
import json
from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory

from PySide6.QtGui import QImage
from cursors import load, geometry, destroy
from build_theme import THEME, ROOT, build_schemes

RING_ROLES = ("wait", "wait-static")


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


def read_cur(data, n, point, opaque=True):
    hdr = unpack_from("<HHHBBBBHHII",data)
    verify(hdr==(0,2,1,n,n,0,0,*point,len(data)-22,22),"CUR size or hotspot")
    verify(unpack_from("<IiiHHI",data,22)==(40,n,2*n,1,32,0),"CUR bitmap header")
    size = 4*n*n
    verify(len(data)==62+size+4*((n+31)//32)*n, "CUR bitmap length")
    im = QImage(data[62:62+size], n, n, n*4, QImage.Format.Format_ARGB32)
    if opaque:
        verify(im.pixelColor(point[0],n-1-point[1]).alpha()>0, "Transparent hotspot")
    return im.flipped()


def load_check(path, n, point):
    h = load(path, n)
    try:
        dims = geometry(h)
        verify(dims == (n, n, *point), "Win32 geometry")
    finally:
        destroy(h)
    return list(dims)


def check(root=ROOT / "assets"):
    report = []
    for index, n in enumerate(THEME["sizes"]):
        for role, spec in THEME["roles"].items():
            count, ticks = spec.get("frames", 1), spec.get("ticks", 0)
            point = spec["hotspots"][index]
            suffix = "ani" if count > 1 else "cur"
            path = root / f"{role}-{n}.{suffix}"
            data = frames(path.read_bytes(), count, ticks)
            verify(len(set(data)) == count, "Repeated frame")
            images = [read_cur(f, n, point, opaque=role not in RING_ROLES) for f in data]
            preview = QImage(str(path.with_suffix(".png"))).convertToFormat(QImage.Format.Format_ARGB32)
            verify(preview == images[0], "Preview mismatch: " + path.name)
            if role == "working":
                base = QImage(str(root / f"arrow-a-{n}.png")).convertToFormat(QImage.Format.Format_ARGB32)
                for frame in images:
                    for x in range(n):
                        for y in range(n):
                            if x < n*19//32 or y >= (n*13+31)//32:
                                verify(frame.pixel(x,y)==base.pixel(x,y),"Arrow movement")
            if role == "wait":
                for frame in images:
                    sx = sy = weight = 0
                    for y in range(n):
                        for x in range(n):
                            alpha = frame.pixelColor(x, y).alpha()
                            sx += x * alpha
                            sy += y * alpha
                            weight += alpha
                    verify(abs(sx / weight - (n - 1) / 2) <= 0.5 and
                           abs(sy / weight - (n - 1) / 2) <= 0.5, "Wait ring drift")
            dims = load_check(path, n, point)
            report.append(dict(file=path.name, width=n, hotspot=point, frames=count,
                               ticks_per_frame=ticks, win32=dims, status="pass"))
    verify(len(report) == len(THEME["sizes"]) * len(THEME["roles"]), "Role count")
    return report


def check_scheme(scheme, root, assets=ROOT / "assets"):
    index = THEME["sizes"].index(scheme["size"])
    n = scheme["size"]
    folder = root / scheme["id"]
    names = sorted(p.name for p in folder.iterdir())
    rows = []
    for state in THEME["states"]:
        role = state["static" if scheme["static"] else "role"]
        spec = THEME["roles"][role]
        count, ticks = spec.get("frames", 1), spec.get("ticks", 0)
        point = spec["hotspots"][index]
        suffix = "ani" if count > 1 else "cur"
        path = folder / f"{state['id']}.{suffix}"
        verify(path.read_bytes() == (assets / f"{role}-{n}.{suffix}").read_bytes(),
               "Scheme copy drift: " + path.name)
        data = frames(path.read_bytes(), count, ticks)
        verify(len(set(data)) == count, "Repeated scheme frame")
        [read_cur(f, n, point, opaque=role not in RING_ROLES) for f in data]
        dims = load_check(path, n, point)
        rows.append(dict(scheme=scheme["id"], state=state["id"], width=n, hotspot=point,
                         frames=count, ticks_per_frame=ticks, win32=dims, status="pass"))
    verify(len(names) == len(THEME["states"]), "Scheme file count: " + scheme["id"])
    return rows


def check_schemes(assets=ROOT / "assets", out=None):
    rows = []
    with TemporaryDirectory() as tmp:
        target = Path(out) if out else Path(tmp)
        build_schemes(target, assets)
        for scheme in THEME["schemes"]:
            rows.extend(check_scheme(scheme, target, assets))
    return rows


if __name__=="__main__":
    resources = check()
    schemes = check_schemes()
    record = dict(theme=THEME["name"], version=THEME["version"],
                  resources=resources, schemes=schemes)
    (ROOT/"docs"/"win32_validation_v2.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print("Verified", len(resources), "resources,", sum(row["frames"] for row in resources),
          "frames,", len(schemes), "scheme files")
