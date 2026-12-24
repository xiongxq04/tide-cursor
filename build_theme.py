"""Build original SVG artwork at both pixel sizes. No global cursor changes."""
from pathlib import Path
import json
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from cursors import encode_cur, encode_ani

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "theme"
THEME = json.loads((SRC / "tide.json").read_text(encoding="utf8"))


def draw_svg(painter, stem):
    content = (SRC / (stem + ".svg")).read_text(encoding="utf8")
    for key, base in dict(ink="#102B49", white="#F8FBFF", blue="#2677D9", aqua="#78D7F5").items():
        content = content.replace(base, THEME["palette"][key])
    svg = QSvgRenderer(content.encode())
    if not svg.isValid():
        raise ValueError(stem)
    svg.render(painter, QRectF(0, 0, 32, 32))


def raster(role, size, frame=0, count=1):
    im = QImage(size*4, size*4, QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    with QPainter(im) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(size/8, size/8)
        for layer in THEME["roles"][role].get("layers", [{"svg": role}]):
            if layer.get("spin"):
                cx, cy = layer["spin"]
                p.save()
                p.translate(cx, cy)
                p.rotate(360 * frame / count)
                p.translate(-cx, -cy)
                draw_svg(p, layer["svg"])
                p.restore()
            else:
                draw_svg(p, layer["svg"])
    out = im.scaled(size, size, Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
    out.setDotsPerMeterX(3780)
    out.setDotsPerMeterY(3780)
    return out


def build(out=ROOT / "assets"):
    out.mkdir(parents=True, exist_ok=True)
    for index, size in enumerate(THEME["sizes"]):
        for role, spec in THEME["roles"].items():
            hotspot = spec["hotspots"][index]
            count = spec.get("frames", 1)
            frames = []
            for i in range(count):
                pic = raster(role, size, i, count)
                if i == 0 and not pic.save(str(out / f"{role}-{size}.png")):
                    raise OSError(out)
                frames.append(encode_cur(pic, hotspot))
            binary = frames[0] if count == 1 else encode_ani(frames, spec["ticks"])
            suffix = "cur" if count == 1 else "ani"
            (out / f"{role}-{size}.{suffix}").write_bytes(binary)


def scheme_files():
    for scheme in THEME["schemes"]:
        index = THEME["sizes"].index(scheme["size"])
        for state in THEME["states"]:
            role = state["static" if scheme["static"] else "role"]
            spec = THEME["roles"][role]
            suffix = "ani" if spec.get("frames", 1) > 1 else "cur"
            yield scheme, state, role, f"{role}-{scheme['size']}.{suffix}", f"{state['id']}.{suffix}"


def build_schemes(out, role_dir=ROOT / "assets"):
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for scheme, state, _, source_name, target_name in scheme_files():
        folder = out / scheme["id"]
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / target_name
        target.write_bytes((role_dir / source_name).read_bytes())
        written.append(target)
    return written


if __name__ == "__main__":
    build()
