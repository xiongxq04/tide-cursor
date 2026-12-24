"""Windows comparison: python -B bench_clickgen_v1.py. Writes only build/ and docs/.
Requires the unpacked Clickgen source, Pillow, PySide6 and NumPy. No installation.
"""
import ctypes as c
import hashlib
import io
import json
import math
from pathlib import Path
import platform
import site
from statistics import median
from struct import pack, unpack, unpack_from
import sys
from time import perf_counter_ns
from zipfile import ZipFile, ZIP_DEFLATED
import winreg

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build" / "clickgen_compare_v1"
CG = ROOT / "clickgen-main" / "src"
if not (CG / "clickgen" / "__init__.py").is_file():
    raise FileNotFoundError(CG)
sys.path.insert(0, str(CG))
sys.dont_write_bytecode = True
try:
    import numpy
except ModuleNotFoundError:
    # The writer package imports its X11 sibling even for Windows output.
    sys.path.append(site.getusersitepackages())
    import numpy
import clickgen
from clickgen.parser import open_blob
from clickgen.writer import to_win
from clickgen.cursors import CursorImage, CursorFrame
from PIL import Image
import PySide6
from PySide6.QtCore import QBuffer, QIODevice, QEvent, QPointF, Qt
from PySide6.QtGui import QImage, QMouseEvent
import app
from build_theme import THEME, raster
from cursors import api, gdi, user, load, destroy, geometry, encode_cur, encode_ani, get_cursor
from verify import chunks, read_cur

ENGINES = ("tide", "clickgen")
REPEATS = 60


def validate(ok, why):
    if not ok:
        raise ValueError(why)


def snapshot():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Cursors") as key:
        return sorted(winreg.EnumValue(key, i) for i in range(winreg.QueryInfoKey(key)[1]))


def png(image):
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    validate(image.save(buf, "PNG"), "PNG conversion")
    return bytes(buf.data())


def mkdata():
    inputs = {}
    for j, n in enumerate(THEME["sizes"]):
        for role, spec in THEME["roles"].items():
            count = spec.get("frames", 1)
            hot = tuple(spec["hotspots"][j])
            name = f"{role}-{n}." + ("cur" if count == 1 else "ani")
            imgs = [raster(role, n, i, count) for i in range(count)]
            blobs = [png(im) for im in imgs]
            inputs[name] = (n, hot, spec.get("ticks", 0), imgs, blobs)
    return inputs


def tide(images, hot, ticks):
    frames = [encode_cur(im, hot) for im in images]
    return frames[0] if len(frames) == 1 else encode_ani(frames, ticks)


def parse(blobs, hot, n, ticks):
    # Local 2.2.5 writer emits round(delay * 2) in the rate chunk. Test the bytes below.
    return open_blob(blobs, hot, sizes=[n], delay=ticks / 2).frames


def export(inputs, engine, mode):
    result = {}
    for name, (n, hot, ticks, imgs, blobs) in inputs.items():
        if engine == "tide":
            if mode == "png":
                imgs = [QImage.fromData(b, "PNG") for b in blobs]
            result[name] = tide(imgs, hot, ticks)
        else:
            if mode == "qt":
                blobs = [png(im) for im in imgs]
            if mode == "direct":
                frames = []
                for im in imgs:
                    rgba = im.convertToFormat(QImage.Format.Format_RGBA8888)
                    pil = Image.frombytes("RGBA", (n, n), bytes(rgba.constBits()))
                    frames.append(CursorFrame([CursorImage(pil, hot, n)], delay=ticks / 2))
            else:
                frames = parse(blobs, hot, n, ticks)
            ext, data = to_win(frames)
            validate(name.endswith(ext), name)
            result[name] = data
    return result


def extract(data, n, hot, ticks, count):
    if count == 1:
        icons = [data]
    else:
        ((riff, payload),) = chunks(data)
        validate(riff == b"RIFF" and payload[:4] == b"ACON", "RIFF")
        parts = dict(chunks(payload[4:]))
        head = unpack("<9I", parts[b"anih"])
        validate(head[1:3] == (count, count) and head[8] == 1, "ANI steps")
        delays = (unpack(f"<{count}I", parts[b"rate"]) if b"rate" in parts
                  else (head[7],) * count)
        validate(delays == (ticks,) * count, "ANI timing")
        validate(parts[b"LIST"][:4] == b"fram", "ANI frame list")
        icons = [v for k, v in chunks(parts[b"LIST"][4:]) if k == b"icon"]
        validate(len(icons) == len(set(icons)) == count, "ANI distinct frames")
    pixels = []
    for icon in icons:
        validate(unpack_from("<HHHBBBBHHII", icon) ==
                 (0,2,1,n,n,0,0,*hot,len(icon)-22,22), "CUR geometry")
        if icon[22:26] == b"\x89PNG":
            with Image.open(io.BytesIO(icon[22:])) as im:
                validate(im.size == (n,n), "PNG size")
                pixels.append(im.convert("RGBA").tobytes())
        else:
            im = read_cur(icon, n, hot).convertToFormat(QImage.Format.Format_RGBA8888)
            pixels.append(bytes(im.constBits()))
    return pixels


ptr, integer = c.c_void_p, c.c_int
make_dc = api(gdi.CreateCompatibleDC,ptr,ptr)
make_image = api(gdi.CreateDIBSection,ptr,ptr,ptr,integer,c.POINTER(ptr),ptr,integer)
select_obj = api(gdi.SelectObject,ptr,ptr,ptr)
delete_dc = api(gdi.DeleteDC,integer,ptr)
delete_obj = api(gdi.DeleteObject,integer,ptr)
draw = api(user.DrawIconEx,integer,ptr,integer,integer,ptr,integer,integer,integer,ptr,integer)
flush = api(gdi.GdiFlush,integer)


def win_pixels(path, n, hot, count):
    h = load(path, n)
    dc = make_dc(None)
    data = ptr()
    header = pack("<IiiHH6I",40,n,-n,1,32,0,4*n*n,0,0,0,0)
    bitmap = make_image(dc,header,0,c.byref(data),None,0)
    prev = select_obj(dc,bitmap)
    try:
        validate(bitmap and data.value and prev, "DIB")
        validate(geometry(h) == (n,n,*hot), "Win32 hotspot " + str(path))
        rows = []
        for bg in (0,255):
            for frame in range(count):
                c.memset(data,bg,4*n*n)
                validate(draw(dc,0,0,h,n,n,frame,None,3), "DrawIconEx")
                flush()
                rows.append(c.string_at(data,4*n*n))
        validate(len(set(rows[:count])) == count, "Win32 duplicate frames")
        return rows
    finally:
        select_obj(dc,prev)
        delete_obj(bitmap)
        delete_dc(dc)
        destroy(h)


def compare(a, b):
    diffs = [abs(x-y) for u,v in zip(a,b,strict=True) for x,y in zip(u,v,strict=True) if x!=y]
    return {"different_frames":sum(u!=v for u,v in zip(a,b)), "channel_diffs":len(diffs),
            "max_channel_delta":max(diffs,default=0)}


def verify(inputs):
    files = {}
    for engine in ENGINES:
        d = OUT / engine
        d.mkdir(exist_ok=True,parents=True)
        batch = export(inputs,engine,"qt")
        for mode in ("direct", "png"):
            validate(export(inputs, engine, mode) == batch, f"{engine} {mode}: output mismatch")
        for name, data in batch.items():
            if engine == "tide":
                validate(data == (ROOT/"assets"/name).read_bytes(), "Production mismatch")
            (d/name).write_bytes(data)
            (d/Path(name).with_suffix(".png")).write_bytes(inputs[name][-1][0])
        files[engine] = batch
    rows = []
    for name, (n,hot,ticks,images,blobs) in inputs.items():
        raw = [extract(files[e][name],n,hot,ticks,len(images)) for e in ENGINES]
        native = [win_pixels(OUT/e/name,n,hot,len(images)) for e in ENGINES]
        rows.append(dict(name=name,hotspot=hot,frames=len(images),ticks=ticks,
                         bytes={e:len(files[e][name]) for e in ENGINES},
                         rgba=compare(*raw),draw_black_white=compare(*native)))
    return rows


def stats(seq):
    return dict(median=median(seq),p95=sorted(seq)[math.ceil(.95*len(seq))-1],raw=seq)


def bench(fn, repetitions=REPEATS, warm=6):
    samples = {e:[] for e in ENGINES}
    for i in range(-warm,repetitions):
        for e in ENGINES[::1 if i%2==0 else -1]:
            start = perf_counter_ns()
            fn(e)
            duration = (perf_counter_ns()-start)/1e6
            if i>=0:
                samples[e].append(duration)
    return {k:stats(v) for k,v in samples.items()}


def load_batch(paths):
    # Pre-resolve names to isolate Win32 requests from Python path resolution.
    from cursors import load_image
    for path,n in paths:
        h = load_image(None,path,2,n,n,0x10)
        validate(h and destroy(h), "load/free " + path)


def movement(qt, rounds=30, batch=240):
    class Probe(app.Studio):
        paints = 0
        def paintEvent(self, event):
            self.paints += 1
            super().paintEvent(event)

    w = Probe()
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    w.show()
    qt.processEvents()
    bank = {}
    results = {}
    try:
        for e in ENGINES:
            for n in (32,48):
                for role in ("arrow-a", "arrow-b"):
                    bank[e,role,n] = load(OUT/e/f"{role}-{n}.cur",n)
        events = []
        for i in range(batch):
            pos = QPointF((300+2*i)*w.width()/960,(189+i%20)*w.height()/640)
            events.append(QMouseEvent(QEvent.MouseMove,pos,pos,Qt.NoButton,Qt.NoButton,Qt.NoModifier))
        for mode,role in enumerate(("arrow-a","arrow-b")):
            for n in (32,48):
                w.n,w.mode = n,mode
                samples = {e:[] for e in ENGINES}
                paints = {e:0 for e in ENGINES}
                old = w.handles[role,n]
                try:
                    for i in range(-4, rounds):
                        for e in ENGINES[::1 if i%2==0 else -1]:
                            h = bank[e,role,n]
                            w.handles[role,n] = h
                            for ev in events[:10]:
                                qt.sendEvent(w,ev)
                                qt.processEvents()
                            validate(get_cursor()==h, "Arrow activation")
                            w.paints = 0
                            start = perf_counter_ns()
                            for ev in events:
                                qt.sendEvent(w,ev)
                                qt.processEvents()
                            t = (perf_counter_ns()-start)/1000/batch
                            validate(get_cursor()==h,"Arrow changed")
                            if i>=0:
                                samples[e].append(t)
                                paints[e] += w.paints
                finally:
                    w.handles[role,n] = old
                results[f"{role}-{n}"] = {e:dict(**stats(samples[e]),paints=paints[e]) for e in ENGINES}
        return results
    finally:
        if get_cursor() in bank.values():
            app.set_cursor(w.stock["arrow"])
        for handle in bank.values():
            destroy(handle)
        w.close()


def extras(summary):
    compressed = {}
    for e in ENGINES:
        buffer = io.BytesIO()
        with ZipFile(buffer, "w", ZIP_DEFLATED, compresslevel=9) as z:
            for row in sorted(summary["files"], key=lambda r:r["name"]):
                path = OUT / e / row["name"]
                validate(path.stat().st_size == row["bytes"][e], "Unexpected output size")
                z.writestr(path.name, path.read_bytes())
        compressed[e] = len(buffer.getvalue())
    summary["zip_deflate_9_bytes"] = compressed
    for name in ("benchmarks","move_us"):
        for row in summary[name].values():
            pairs = zip(row["tide"]["raw"], row["clickgen"]["raw"], strict=True)
            diff = [b-a for a,b in pairs]
            row["paired"] = dict(clickgen_faster=sum(d < 0 for d in diff),
                                 tide_faster=sum(d > 0 for d in diff),
                                 tied=diff.count(0), median_clickgen_minus_tide=median(diff))


def main():
    before = snapshot()
    qt = app.QApplication([])
    inputs = mkdata()
    validate(clickgen.__version__=="2.2.5","Recheck rate conversion for this Clickgen version")
    print("Checking matched files",flush=True)
    rows = verify(inputs)
    meta = dict(platform=platform.platform(),python=sys.version,qt=PySide6.__version__,
                pillow=Image.__version__,numpy=numpy.__version__,clickgen=clickgen.__version__,
                dpr=qt.primaryScreen().devicePixelRatio(),hz=qt.primaryScreen().refreshRate(),
                digests={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in [CG/"clickgen/writer/windows.py",CG/"clickgen/parser/png.py",
                                  ROOT/"app.py",ROOT/"cursors.py",ROOT/"build_theme.py"]})
    paths = {e:[(str((OUT/e/k).resolve()),v[0]) for k,v in inputs.items()] for e in ENGINES}
    metrics, motion = {}, {}
    def collect(out, key, run):
        slot = out.setdefault(key, {e:dict(raw=[]) for e in ENGINES})
        for e in ENGINES:
            values = slot[e]["raw"] + run[e]["raw"]
            count = slot[e].get("paints", 0) + run[e].get("paints", 0)
            slot[e].update(stats(values))
            if "paints" in run[e]:
                slot[e]["paints"] = count
    for trial in range(3):
        print("Trial", trial + 1, flush=True)
        for kind in ("png","qt","direct"):
            collect(metrics, kind+"_ms", bench(lambda e:export(inputs,e,kind)))
        collect(metrics, "load_destroy_ms", bench(lambda e:load_batch(paths[e])))
        collect(metrics, "arrow32_load_destroy_ms", bench(lambda e:load_batch(paths[e][:1])))
        for key, samples in movement(qt).items():
            collect(motion, key, samples)
    validate(snapshot() == before,"Cursor settings changed")
    summary = dict(metadata=meta,files=rows,benchmarks=metrics,move_us=motion,
                   trials=3,build_rounds_per_trial=REPEATS,move_rounds_per_trial=30,
                   movement_events_per_round=240,settings_unchanged=True)
    extras(summary)
    (ROOT/"docs"/"clickgen_benchmark_v1.json").write_text(json.dumps(summary,indent=2)+"\n","utf8")
    print("Bytes", {e:sum(r["bytes"][e] for r in rows) for e in ENGINES})
    for k,v in {**metrics,**motion}.items():
        print(k, {e:(round(s["median"],6),round(s["p95"],6),s.get("paints")) for e,s in v.items()})
    print("Differences", [r for r in rows if r["rgba"]["channel_diffs"] or r["draw_black_white"]["channel_diffs"]])


if __name__ == "__main__":
    main()
