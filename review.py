"""Render a native-size comparison sheet with magnified pixel-level hotspots."""
import sys
from PySide6.QtGui import QGuiApplication, QPainter, QImage, QColor, QFont
from PySide6.QtCore import Qt, QRect
from build_theme import THEME, ROOT


def sheet():
    out = QImage(1080, 688, QImage.Format.Format_RGB32)
    out.fill(QColor("#f0f5fa"))
    with QPainter(out) as p:
        def label(x,y,s,sz=16,c="#102b49",bold=False):
            font=QFont("Microsoft YaHei UI")
            font.setPixelSize(sz)
            font.setBold(bold)
            p.setFont(font)
            p.setPen(QColor(c))
            p.drawText(x,y,s)
        label(38,54,"潮汐    /    指针原型",26,bold=True)
        label(744,52,"原尺寸对照     ·     红框标出实际热点像素",15,"#546d87")
        for i,(role,title) in enumerate(zip(THEME["roles"],["A    尾鳍轮廓","B    内嵌鲸尾","链接选择","文本选择","后台运行"])):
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


if __name__=="__main__":
    app=QGuiApplication(sys.argv)
    sheet()
