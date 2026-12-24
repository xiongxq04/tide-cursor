"""Scalable artwork for the desktop test area."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainterPath, QLinearGradient, QPen


def box(p, rect, color, radius=12, stroke=None):
    p.setPen(QPen(QColor(stroke), 1.3) if stroke else Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(*rect), radius, radius)


def text(p, x, y, s, size=14, c="#142f4b", bold=False, center=False):
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(size)
    font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    p.setFont(font)
    p.setPen(QColor(c))
    if center:
        x -= p.fontMetrics().horizontalAdvance(s) / 2
    p.drawText(QPointF(x, y), s)


def fluke(p, x, y, scale, color):
    p.save()
    p.translate(x, y)
    p.scale(scale, scale)
    path = QPainterPath(QPointF(0, -5))
    path.cubicTo(-9, -24, -29, -28, -46, -29)
    path.cubicTo(-43, -9, -35, -5, -21, -1)
    path.cubicTo(-9, 3, -7, 10, -7, 19)
    path.lineTo(7, 19)
    path.cubicTo(7, 10, 9, 3, 21, -1)
    path.cubicTo(35, -5, 43, -9, 46, -29)
    path.cubicTo(29, -28, 9, -24, 0, -5)
    p.fillPath(path, QColor(color))
    p.restore()


def ocean(p, rect):
    x, y, w, h = rect
    p.save()
    path = QPainterPath()
    path.addRoundedRect(QRectF(*rect), 19, 19)
    p.setClipPath(path)
    p.translate(x, y)
    p.scale(w/660, h/268)
    sky = QLinearGradient(0, 0, 280, 360)
    sky.setColorAt(0, QColor("#e0f4ff"))
    sky.setColorAt(1, QColor("#90cdf8"))
    p.fillRect(QRectF(0, 0, 660, 268), sky)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#fff7db"))
    p.drawEllipse(QPointF(515, 120), 66, 66)
    for x0,y0,length in [(341,80,39),(355,88,20),(577,50,35),(570,58,17),(420,125,24)]:
        box(p,(x0,y0,length,2),"#bfffffff",1)
    for x0,y0,s in [(397,63,0.85),(420,54,0.6),(604,104,0.75)]:
        bird=QPainterPath(QPointF(x0-10*s,y0-3*s))
        bird.quadTo(x0-3*s,y0-4*s,x0,y0+2*s)
        bird.quadTo(x0+3*s,y0-4*s,x0+10*s,y0-3*s)
        p.strokePath(bird,QPen(QColor("#659fc8"),1.7))
    def wave(y0, c, coords):
        wavepath = QPainterPath(QPointF(-1,y0))
        for i in range(0,len(coords),6):
            wavepath.cubicTo(*coords[i:i+6])
        wavepath.lineTo(661,269)
        wavepath.lineTo(-1,269)
        wavepath.closeSubpath()
        p.fillPath(wavepath,QColor(c))
    wave(197,"#8ad7e9",[180,173,310,222,469,170,548,144,596,180,662,150])
    wave(202,"#53b7e5",[195,193,288,264,452,187,569,139,602,193,662,172])
    p.save()
    p.translate(512,164)
    p.rotate(-12)
    fluke(p,0,0,1.52,"#17589a")
    p.restore()
    for xx,yy,r in [(454,158,3),(468,145,2),(562,149,4),(573,139,2),(446,167,2)]:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#effdff"))
        p.drawEllipse(QPointF(xx,yy),r,r)
    wave(233,"#278bce",[105,204,213,248,381,215,525,185,535,153,661,201])
    wave(247,"#246cbb",[183,282,247,211,398,230,523,246,579,196,661,210])
    wave(268,"#19569f",[191,238,284,274,430,246,520,232,613,246,661,220])
    for xx,yy,length in [(361,224,42),(406,220,24),(448,201,13),(550,207,48),(493,220,22),(158,238,51),(77,224,18)]:
        box(p,(xx,yy,length,2),"#86ffffff",1)
    p.restore()
