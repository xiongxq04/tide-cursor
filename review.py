"""Render a native-size comparison sheet with magnified pixel-level hotspots."""
import sys
from PySide6.QtGui import QGuiApplication, QPainter, QImage, QColor, QFont
from PySide6.QtCore import Qt, QRect
from build_theme import THEME, ROOT


def title_font(size, bold=False):
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(size)
    font.setBold(bold)
    return font


def sheet():
    out = QImage(1080, 688, QImage.Format.Format_RGB32)
    out.fill(QColor("#f0f5fa"))
    with QPainter(out) as p:
        def label(x,y,s,sz=16,c="#102b49",bold=False):
            p.setFont(title_font(sz, bold))
            p.setPen(QColor(c))
            p.drawText(x,y,s)
        label(38,54,"潮汐    /    指针原型",26,bold=True)
        label(744,52,"原尺寸对照     ·     红框标出实际热点像素",15,"#546d87")
        for i,(role,title) in enumerate(zip(THEME["roles"],["A1   正脸抱鱼","A2   侧脸趴尾","链接选择","文本选择","后台运行"])):
            x=36+i*204
            label(x+12,105,title,17,bold=True)
            for j,n in enumerate([32,48]):
                y=126+268*j
                im=QImage(str(ROOT/"assets"/f"{role}-{n}.png"))
                p.fillRect(x,y,190,70,QColor("#ffffff"))
                p.fillRect(x+95,y,95,70,QColor("#13263e"))
                for u in [47,142]:
                    p.drawImage(x+u-n//2,y+35-n//2,im)
                p.fillRect(x,y+72,190,181,QColor("#e1eaf4"))
                scale=4 if n==32 else 3
                d=n*scale
                a,b=x+(190-d)//2,y+77+(146-d)//2
                p.drawImage(QRect(a,b,d,d),im)
                u,v=THEME["roles"][role]["hotspots"][j]
                p.setPen(QColor("#ef452d"))
                p.drawRect(a+u*scale,b+v*scale,scale,scale)
                label(x+26,y+242,f"{n} px   ·   {scale}×    ({u}, {v})",14,"#49637c")
    if not out.save(str(ROOT/"docs"/"Tide_review_v1.png")):
        raise OSError("preview")


def states():
    entries = [(s["label"], s["id"], s["role"]) for s in THEME["states"]]
    entries += [("后台运行 · 静态", "AppStarting static", "working-static"),
                ("忙 · 静态", "Wait static", "wait-static")]
    cols, cw, ch = 3, 470, 222
    rows = (len(entries) + cols - 1) // cols
    out = QImage(30 + cols * cw + 10, 86 + rows * ch, QImage.Format.Format_RGB32)
    out.fill(QColor("#f0f5fa"))
    with QPainter(out) as p:
        def label(x, y, s, sz=16, c="#102b49", bold=False, right=None):
            p.setFont(title_font(sz, bold))
            p.setPen(QColor(c))
            if right is not None:
                x = right - p.fontMetrics().horizontalAdvance(s)
            p.drawText(x, y, s)
        label(36, 50, "潮汐    /    17 种状态对照", 26, bold=True)
        label(760, 48, "原尺寸 32 / 48 px     ·     放大图红框标出实际热点像素", 15, "#546d87")
        for i, (name, title, role) in enumerate(entries):
            x = 30 + (i % cols) * cw
            y = 86 + (i // cols) * ch
            p.fillRect(x, y, cw - 20, ch - 12, QColor("#ffffff"))
            label(x + 12, y + 24, name, 17, bold=True)
            label(0, y + 24, title, 13, "#546d87", right=x + cw - 32)
            hot = THEME["roles"][role]["hotspots"]
            for j, (n, bx, by) in enumerate([(32, 12, 34), (48, 12, 90)]):
                im = QImage(str(ROOT / "assets" / f"{role}-{n}.png"))
                for k, bg in enumerate(["#ffffff", "#152d47"]):
                    p.fillRect(x + bx + k * 54, y + by, 52, 52, QColor(bg))
                    p.drawImage(x + bx + k * 54 + (52 - n) // 2, y + by + (52 - n) // 2, im)
            for j, (n, mx, scale) in enumerate([(32, 130, 4), (48, 266, 3)]):
                im = QImage(str(ROOT / "assets" / f"{role}-{n}.png"))
                d = n * scale
                p.fillRect(x + mx, y + 34, d, d, QColor("#e1eaf4"))
                p.drawImage(QRect(x + mx, y + 34, d, d), im)
                u, v = hot[j]
                p.setPen(QColor("#ef452d"))
                p.drawRect(x + mx + u * scale, y + 34 + v * scale, scale, scale)
                caption = f"{n} px  ·  {scale}×  ·  ({u}, {v})"
                p.setFont(title_font(12))
                p.setPen(QColor("#49637c"))
                p.drawText(x + mx + (d - p.fontMetrics().horizontalAdvance(caption)) // 2,
                           y + 200, caption)
    if not out.save(str(ROOT / "docs" / "Tide_states_v1.png")):
        raise OSError("states preview")


if __name__ == "__main__":
    app = QGuiApplication(sys.argv)
    sheet()
    states()
