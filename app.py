"""Window-local Win32 cursor gallery. No installation or global hooks."""
from pathlib import Path
from ctypes.wintypes import MSG
from time import perf_counter
from math import hypot
import sys

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QImage, QIcon, QCursor, QFont, QFontMetricsF
from PySide6.QtWidgets import QApplication, QWidget, QMessageBox

from cursors import load, load_system, set_cursor, get_cursor, destroy, geometry
from paint import box, text, fluke, ocean

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ROLES = ("arrow-a", "arrow-b", "hand", "text", "working")
SKY = (270, 127, 658, 264)
START = (302, 254, 133, 42)
LINK = (270, 409, 205, 96)
COPY = (489, 409, 229, 96)
WAIT = (732, 409, 196, 96)
LINE = "潮水漫过蓝色的海岸"
POINTS = [(0.46,0.46),(0.81,0.76),(0.18,0.33),(0.64,0.64),(0.86,0.29),
          (0.31,0.69),(0.56,0.28),(0.17,0.72),(0.74,0.43),(0.40,0.61)]
BLUE, DARK, MUTED = "#1965cc", "#112e4d", "#58718a"
OPTIONS = [(22, 133 + 75*i, 202, 64) for i in range(3)]
SIZES = [(26+98*i, 409, 94, 38) for i in range(2)]
BACKS = [(22+i*70, 514, 62, 54) for i in range(3)]
LABELS = ["A   正脸抱鱼", "B   侧脸趴尾", "系统指针"]


def inside(rect, pos):
    x, y, width, height = rect
    return x <= pos[0] <= x + width and y <= pos[1] <= y + height


class Studio(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("潮汐  ·  指针试用")
        self.setWindowIcon(QIcon(str(ASSETS / "arrow-a-48.png")))
        area = self.screen().availableGeometry()
        scale = min(1., (area.height()-55)/640, (area.width()-20)/960)
        self.setFixedSize(round(960*scale), round(640*scale))
        self.setMouseTracking(True)
        self.mode, self.n, self.bg = 0, 32, 0
        self.over = (-1,-1)
        self.drag = None
        self.split = 600
        self.selected = (0,0)
        self.followed = False
        self.results = {}
        self.step = None
        self.misses = 0
        self.images, self.handles = {}, {}
        self.stock = {k:load_system(None,v) for k,v in {
            "arrow":32512, "hand":32649, "text":32513, "working":32650, "drag":32644}.items()}
        for n in (32,48):
            for role in ROLES:
                stem = ASSETS / f"{role}-{n}"
                self.images[role,n] = QImage(str(stem.with_suffix(".png")))
                handle = load(stem.with_suffix(".ani" if role=="working" else ".cur"),n)
                self.handles[role,n] = handle
                if geometry(handle)[:2] != (n,n):
                    raise ValueError(f"无法加载 {stem.name}")
        self.linefont = QFont("Microsoft YaHei UI")
        self.linefont.setPixelSize(17)
        fm = QFontMetricsF(self.linefont)
        self.columns = [510 + fm.horizontalAdvance(LINE[:i]) for i in range(len(LINE)+1)]

    def local(self, q):
        return (q.x()*960/self.width(), q.y()*640/self.height())

    def target(self):
        x,y = POINTS[self.step]
        return (SKY[0]+x*SKY[2],SKY[1]+y*SKY[3])

    def key(self):
        return self.mode, self.n, self.bg

    def cursor_at(self, pos):
        role = "arrow"
        if self.drag == "split":
            return self.stock["drag"]
        if self.drag == "selection":
            role = "text"
        elif inside(SKY,pos):
            role = "arrow"
        elif inside(LINK,pos):
            role = "hand"
        elif inside(COPY,pos):
            role = "text"
        elif inside(WAIT,pos):
            role = "working"
        elif inside((self.split-6,524,12,54),pos):
            return self.stock["drag"]
        elif any(inside(r,pos) for r in OPTIONS+SIZES+BACKS):
            return self.stock["hand"]
        else:
            return self.stock["arrow"]
        if self.mode == 2:
            return self.stock[role]
        if role == "arrow":
            role = ROLES[self.mode]
        return self.handles[role,self.n]

    def apply_cursor(self, pos):
        # Compare with the actual Windows handle. Qt can reset it on re-entry.
        handle = self.cursor_at(pos)
        if get_cursor() != handle:
            set_cursor(handle)

    def hover_area(self, pos):
        # Only these areas change appearance when the pointer crosses their edge.
        if inside(SKY, pos):
            return START if self.step is None and inside(START, pos) else None
        for rect in (LINK, COPY, WAIT):
            if inside(rect, pos):
                return rect
        for i, rect in enumerate(OPTIONS):
            if i != self.mode and inside(rect, pos):
                return rect
        return None

    def invalidate(self, rect):
        if rect is None:
            return
        x, y, width, height = rect
        sx, sy = self.width()/960, self.height()/640
        dirty = QRectF(x*sx, y*sy, width*sx, height*sy).toAlignedRect()
        self.update(dirty.adjusted(-3, -3, 3, 3))

    def move_hover(self, pos):
        before = self.hover_area(self.over)
        after = self.hover_area(pos)
        self.over = pos
        if before != after:
            self.invalidate(before)
            self.invalidate(after)

    def nativeEvent(self, kind, message):
        msg = MSG.from_address(int(message))
        # WM_SETCURSOR for the client only. Let Windows handle borders and other windows.
        if msg.message == 0x20 and (msg.lParam & 0xffff)==1 and getattr(self,"handles",None):
            self.apply_cursor(self.local(self.mapFromGlobal(QCursor.pos())))
            return True,1
        return super().nativeEvent(kind,message)

    def mouseMoveEvent(self,event):
        pos = self.local(event.position())
        self.apply_cursor(pos)
        self.move_hover(pos)
        x, _ = pos
        if self.drag == "split":
            split = min(824, max(370, x))
            if self.split != split:
                self.split = split
                self.invalidate((270,522,658,58))
        elif self.drag == "selection":
            end = self.index(x)
            if self.selected[1] != end:
                self.selected = (self.selected[0], end)
                self.invalidate(COPY)

    def index(self,x):
        return min(range(len(self.columns)),key=lambda i:abs(self.columns[i]-x))

    def reset(self):
        self.step = None
        self.misses = 0

    def choose(self, attr, value):
        if getattr(self,attr) != value:
            setattr(self,attr,value)
            self.reset()
        if self.underMouse():
            self.apply_cursor(self.local(self.mapFromGlobal(QCursor.pos())))
        self.update()

    def mousePressEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton:
            return
        self.over = pos = self.local(event.position())
        x,y = pos
        for choices, attr, values in [(OPTIONS,"mode",(0,1,2)),(SIZES,"n",(32,48)),(BACKS,"bg",(0,1,2))]:
            for rect,value in zip(choices,values):
                if inside(rect,pos):
                    self.choose(attr,value)
                    return
        if self.step is not None and inside(SKY,pos):
            tx,ty = self.target()
            if hypot(tx-x,ty-y)<=12:
                self.step += 1
                if self.step == len(POINTS):
                    self.results[self.key()] = (perf_counter()-self.started,self.misses)
                    self.reset()
            else:
                self.misses += 1
        elif inside(START,pos):
            self.step,self.misses,self.started = 0,0,perf_counter()
        elif inside(COPY,pos):
            self.drag = "selection"
            self.selected = (self.index(x),)*2
        elif inside(LINK,pos):
            self.followed = not self.followed
        elif inside((self.split-6,524,12,54),pos):
            self.drag = "split"
        self.update()

    def mouseReleaseEvent(self,event):
        self.drag = None
        if self.rect().contains(event.position().toPoint()):
            pos = self.local(event.position())
            self.apply_cursor(pos)
            self.move_hover(pos)

    def leaveEvent(self,event):
        self.move_hover((-1,-1))
        super().leaveEvent(event)

    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:
            if self.step is None:
                self.close()
            else:
                self.reset()
                self.update()
        elif event.key() in (Qt.Key.Key_A,Qt.Key.Key_B,Qt.Key.Key_S):
            self.choose("mode", [Qt.Key.Key_A,Qt.Key.Key_B,Qt.Key.Key_S].index(event.key()))
        elif event.key()==Qt.Key.Key_C and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            i,j=sorted(self.selected)
            if i!=j:
                QApplication.clipboard().setText(LINE[i:j])
        else:
            super().keyPressEvent(event)

    def closeEvent(self,event):
        if get_cursor() in self.handles.values():
            set_cursor(self.stock["arrow"])
        for handle in self.handles.values():
            destroy(handle)
        self.handles.clear()
        super().closeEvent(event)

    def paintEvent(self,event):
        with QPainter(self) as p:
            p.scale(self.width()/960, self.height()/640)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.fillRect(0,0,960,640,QColor("#f3f7fb"))
            p.fillRect(0,0,246,640,QColor("#ffffff"))
            p.fillRect(0,0,960,73,QColor("#ffffff"))
            box(p,(24,17,40,40),BLUE,12)
            fluke(p,44,39,0.31,"#ffffff")
            text(p,77,46,"潮汐",23,DARK,True)
            text(p,144,44,"指针试用",16,MUTED)
            box(p,(717,33,8,8),"#24ad87",4)
            text(p,735,43,"仅在试用区内生效",14,MUTED)
            text(p,925,43,"rc  02",14,BLUE,True,True)
            box(p,(0,72,960,1),"#e0e9f2",0)
            dirty = p.worldTransform().inverted()[0].mapRect(QRectF(event.rect()))
            if dirty.left() < 246:
                self.sidebar(p)
            if dirty.right() >= 246 and dirty.top() < 395:
                self.scene(p)
            if dirty.right() >= 246 and dirty.bottom() > 403:
                self.samples(p)

    def sidebar(self,p):
        text(p,25,115,"指针样式",15,DARK,True)
        for i,r in enumerate(OPTIONS):
            _,y,_,_ = r
            selected = i==self.mode
            box(p,r,"#edf5ff" if selected else ("#f6f9fc" if inside(r,self.over) else "#ffffff"),
                12,BLUE if selected else "#e1e9f1")
            if i < 2:
                p.drawImage(QRectF(36,y+12,40,40),self.images[ROLES[i],48])
            else:
                box(p,(40,y+19,26,18),"#ffffff",3,MUTED)
                box(p,(52,y+38,2,4),MUTED,1)
                box(p,(46,y+42,14,2),MUTED,1)
            text(p,83,y+38,LABELS[i],15,BLUE if selected else DARK,selected)
            box(p,(190,y+25,14,14),"#ffffff",7,BLUE if selected else "#c6d4e2")
            if selected:
                box(p,(193,y+28,8,8),BLUE,4)
        text(p,25,390,"源图尺寸",15,DARK,True)
        box(p,(22,405,202,46),"#eef3f8")
        for r,n in zip(SIZES,[32,48]):
            if self.n == n:
                box(p,r,"#ffffff",9,"#d5e2ee")
            text(p,r[0]+47,434,f"{n} px",15,BLUE if n==self.n else MUTED,True,True)
        text(p,25,494,"试用背景",15,DARK,True)
        for i,r in enumerate(BACKS):
            x,y,w,h=r
            if self.bg==i:
                box(p,(x-2,y-2,w+4,h+4),"#ffffff",10,BLUE)
            if i==0:
                ocean(p,r)
            else:
                box(p,r,"#ffffff" if i==1 else "#152d47",8,"#e0e8f1")
            text(p,x+31,592,["海面","浅色","深色"][i],13,BLUE if self.bg==i else MUTED,False,True)
        text(p,25,622,"A / B / S  快速切换样式",12,MUTED)

    def scene(self,p):
        dark = self.bg==2
        ink = "#ffffff" if dark else DARK
        sub = "#c2d5ea" if dark else "#3e6282"
        text(p,270,109,"点选测试",18,DARK,True)
        if self.step is not None:
            status = f"已命中  {self.step} / 10     ·     误点  {self.misses}     ·     Esc 结束"
        else:
            status = "系统默认大小" if self.mode==2 else f"{self.n} px"
            status = LABELS[self.mode]+"     /     "+status
        text(p,922-p.fontMetrics().horizontalAdvance(status)*0.8,108,status,14,MUTED)
        if self.bg==0:
            ocean(p,SKY)
        else:
            box(p,SKY,"#152d47" if dark else "#ffffff",18)
        if self.step is not None:
            x,y=self.target()
            box(p,(x-13,y-13,26,26),"#ffffff",13,"#11396a")
            box(p,(x-10,y-10,20,20),"#fa623d",10)
            box(p,(x-3,y-3,6,6),"#ffffff",3)
            return
        last = self.results.get(self.key())
        text(p,302,191,"依次点中 10 个圆点" if not last else "完成 10 次点选",24,ink,True)
        text(p,302,226,"比较不同指针的用时与误点次数" if not last else
             f"本次用时  {last[0]:.2f} 秒      误点  {last[1]} 次",15,sub)
        box(p,START,"#134da8" if inside(START,self.over) else BLUE,12)
        text(p,369,281,"再试一次   →" if last else "开始点选   →",15,"white",True,True)

    def samples(self,p):
        for rect,label in [(LINK,"链接选择"),(COPY,"文本选择"),(WAIT,"后台运行")]:
            x,y,_,_=rect
            box(p,rect,"#ffffff",14, "#86b8f2" if inside(rect,self.over) else "#e1e9f1")
            text(p,x+20,y+30,label,13,MUTED)
        label="已点中，点击重试" if self.followed else "点这里试试链接  ↗"
        text(p,290,475,label,16,BLUE,True)
        box(p,(290,480,p.fontMetrics().horizontalAdvance(label),1),BLUE,0)
        a,b=sorted(self.selected)
        if a!=b:
            box(p,(self.columns[a],455,self.columns[b]-self.columns[a],27),"#bbdfff",1)
        p.setFont(self.linefont)
        p.setPen(QColor(DARK))
        p.drawText(QPointF(510,475),LINE)
        p.drawImage(QRectF(748,449,32,32),self.images["working",32])
        text(p,790,473,"悬停看动画",16,DARK,True)
        box(p,(270,522,658,58),"#ffffff",12,"#e1e9f1")
        box(p,(self.split-1,523,2,56),"#94b5d7",0)
        box(p,(self.split-5,539,10,24),BLUE,5)
        text(p,288,557,"左右拖动",14,MUTED)
        text(p,846,557,"分隔线",14,MUTED)
        for i,name in enumerate(["A","B","系统"]):
            data=self.results.get((i,self.n,self.bg))
            summary=f"{data[0]:.2f} 秒  /  误点 {data[1]}" if data else "未测试"
            text(p,273+i*219,618,name+"    "+summary,14,BLUE if self.mode==i else MUTED,self.mode==i)


def main():
    app=QApplication(sys.argv)
    try:
        window=Studio()
    except Exception as error:
        if "--check" in sys.argv:
            return 3
        QMessageBox.critical(None,"潮汐 · 打开失败",str(error))
        return 1
    if "--check" in sys.argv:
        valid = len(window.handles)==10 and all(not im.isNull() for im in window.images.values())
        valid = valid and not window.grab().isNull()
        window.close()
        return 0 if valid else 2
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
