"""Tide cursor settings + window-local trial gallery."""
from pathlib import Path
from ctypes.wintypes import MSG
from time import perf_counter
from math import hypot
import subprocess
import sys

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QImage, QIcon, QCursor, QFont, QFontMetricsF
from PySide6.QtWidgets import QApplication, QWidget, QMessageBox

from cursors import load, load_system, set_cursor, get_cursor, destroy, geometry
from paint import box, text, fluke, ocean
import scheme_manager

ROOT = Path(__file__).resolve().parent
ASSETS = (Path(sys._MEIPASS) / "assets") if getattr(sys, "frozen", False) else (ROOT / "assets")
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
TABS = [(280, 21, 136, 32), (424, 21, 136, 32)]
SCHEME_CARDS = [(270, 156, 314, 124), (604, 156, 314, 124),
                (270, 296, 314, 124), (604, 296, 314, 124)]
BTN_APPLY = (270, 452, 216, 52)
BTN_RESTORE = (502, 452, 208, 52)
BTN_PANEL = (726, 452, 192, 52)
SETTINGS_HOT = SCHEME_CARDS + [BTN_APPLY, BTN_RESTORE, BTN_PANEL, *TABS]


def inside(rect, pos):
    x, y, width, height = rect
    return x <= pos[0] <= x + width and y <= pos[1] <= y + height


class Studio(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("潮汐  ·  大肥鱼指针")
        self.setWindowIcon(QIcon(str(ASSETS / "arrow-a-48.png")))
        area = self.screen().availableGeometry()
        scale = min(1., (area.height()-55)/640, (area.width()-20)/960)
        self.setFixedSize(round(960*scale), round(640*scale))
        self.setMouseTracking(True)
        self.page = "settings"
        self.settings_root = None
        self.reg_path = "Control Panel\\Cursors"
        self.refresh_cursors = True
        self.scheme_choice = "tide-32-normal"
        self.settings_msg = "点选卡片选方案，再点「应用到系统」立即生效"
        self.settings_ok = True
        self.thumb_imgs = {}
        for size in (32, 48):
            for role in ("arrow-a", "hand", "help", "wait-static"):
                self.thumb_imgs[size, role] = QImage(str(ASSETS / f"{role}-{size}.png"))
        self.active_scheme_id = None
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
        self.refresh_settings_state()
        if self.active_scheme_id is not None:
            self.scheme_choice = self.active_scheme_id

    def refresh_settings_state(self):
        self.active_scheme_id = scheme_manager.current_scheme(self.settings_root, self.reg_path)

    def set_page(self, page):
        if self.page == page:
            return
        if page == "settings" and get_cursor() in self.handles.values():
            set_cursor(self.stock["arrow"])
        self.page = page
        self.over = (-1, -1)
        self.drag = None
        if page == "settings":
            self.refresh_settings_state()
        self.update()

    def apply_selected(self):
        try:
            name = scheme_manager.install_apply(self.scheme_choice, self.settings_root,
                                                self.reg_path, self.refresh_cursors)
            self.settings_msg = f"已应用「{name}」，整个 Windows 立即生效"
            self.settings_ok = True
        except Exception as error:
            self.settings_msg = f"应用失败：{error}"
            self.settings_ok = False
        self.refresh_settings_state()
        self.update()

    def restore_original(self):
        try:
            ok = scheme_manager.restore_original(self.settings_root, self.reg_path,
                                                 self.refresh_cursors)
            self.settings_msg = "已恢复首次应用前保存的指针设置" if ok else "没有找到备份，未做改动"
            self.settings_ok = ok
        except Exception as error:
            self.settings_msg = f"恢复失败：{error}"
            self.settings_ok = False
        self.refresh_settings_state()
        self.update()

    def open_panel(self):
        subprocess.Popen(["rundll32.exe", "shell32.dll,Control_RunDLL", "main.cpl,,1"])

    def local(self, q):
        return (q.x()*960/self.width(), q.y()*640/self.height())

    def target(self):
        x,y = POINTS[self.step]
        return (SKY[0]+x*SKY[2],SKY[1]+y*SKY[3])

    def key(self):
        return self.mode, self.n, self.bg

    def cursor_at(self, pos):
        if self.page == "settings":
            return self.stock["hand"] if any(inside(r, pos) for r in SETTINGS_HOT) else self.stock["arrow"]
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
        if self.page == "settings":
            for rect in SETTINGS_HOT:
                if inside(rect, pos):
                    return rect
            return None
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
        for rect, page in zip(TABS, ("settings", "trial")):
            if inside(rect, pos):
                self.set_page(page)
                return
        if self.page == "settings":
            cfg = scheme_manager.load_config()
            for rect, scheme in zip(SCHEME_CARDS, cfg["schemes"]):
                if inside(rect, pos):
                    self.scheme_choice = scheme["id"]
                    self.update()
                    return
            if inside(BTN_APPLY, pos):
                self.apply_selected()
            elif inside(BTN_RESTORE, pos):
                self.restore_original()
            elif inside(BTN_PANEL, pos):
                self.open_panel()
            return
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
        elif event.key() in (Qt.Key.Key_A,Qt.Key.Key_B,Qt.Key.Key_S) and self.page == "trial":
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
            box(p,(276,17,288,40),"#eef3f8",20)
            for rect, label, page in zip(TABS, ("方案设置", "点选试用"), ("settings", "trial")):
                active = self.page == page
                if active:
                    box(p,rect,"#ffffff",16,"#d5e2ee")
                tx = rect[0] + rect[2]/2
                text(p,tx,rect[1]+22,label,15,BLUE if active else MUTED,active,True)
            if self.page == "settings":
                box(p,(772,33,8,8),"#24ad87" if self.active_scheme_id else "#9aa9b8",4)
                text(p,788,43,"潮汐正在生效" if self.active_scheme_id else "当前非潮汐指针",13,MUTED)
            else:
                box(p,(717,33,8,8),"#24ad87",4)
                text(p,735,43,"仅在试用区内生效",14,MUTED)
            text(p,925,43,"rc  02",14,BLUE,True,True)
            box(p,(0,72,960,1),"#e0e9f2",0)
            if self.page == "settings":
                self.settings_page(p)
                return
            dirty = p.worldTransform().inverted()[0].mapRect(QRectF(event.rect()))
            if dirty.left() < 246:
                self.sidebar(p)
            if dirty.right() >= 246 and dirty.top() < 395:
                self.scene(p)
            if dirty.right() >= 246 and dirty.bottom() > 403:
                self.samples(p)

    def settings_page(self, p):
        cfg = scheme_manager.load_config()
        p.fillRect(0, 73, 246, 567, QColor("#ffffff"))
        text(p, 25, 114, "当前系统指针", 15, DARK, True)
        box(p, (22, 128, 202, 92), "#f6f9fc", 12, "#e1e9f1")
        active_scheme = next((s for s in cfg["schemes"] if s["id"] == self.active_scheme_id), None)
        thumb_role = "arrow-a"
        if active_scheme:
            thumb_size = active_scheme["size"]
            thumb_path = ASSETS / f"arrow-a-{thumb_size}.png"
            p.drawImage(QRectF(34, 145, 56, 56), QImage(str(thumb_path)))
            name = active_scheme["name"]
        else:
            p.drawImage(QRectF(34, 145, 56, 56), self.images["arrow-a", 48])
            name = "非潮汐方案"
        text(p, 100, 165, name, 13, DARK, True)
        text(p, 100, 190, "正在生效" if active_scheme else "可点卡片切换", 12, MUTED)

        text(p, 25, 264, "原指针备份", 15, DARK, True)
        backed = scheme_manager.has_backup(self.settings_root)
        text(p, 25, 292, "已自动保存" if backed else "首次应用时保存", 13, BLUE if backed else MUTED, backed)
        text(p, 25, 316, "恢复只还原指针，不动其他设置", 11, MUTED)
        ocean(p, (22, 372, 202, 236))
        p.drawImage(QRectF(82, 440, 84, 84), self.images["arrow-a", 48])
        text(p, 123, 564, "大肥鱼 · 潮汐", 14, DARK, True, True)

        text(p, 270, 112, "选择潮汐方案", 19, DARK, True)
        text(p, 270, 137, "应用后对整个 Windows 生效；文件复制到本机固定目录，关闭本窗口不影响使用", 13, MUTED)
        for i, (rect, scheme) in enumerate(zip(SCHEME_CARDS, cfg["schemes"])):
            x, y, w, h = rect
            selected = self.scheme_choice == scheme["id"]
            hovered = inside(rect, self.over)
            fill = "#edf5ff" if selected else ("#f6f9fc" if hovered else "#ffffff")
            box(p, rect, fill, 14, BLUE if selected else "#e1e9f1")
            text(p, x+20, y+34, scheme["name"], 16, BLUE if selected else DARK, True)
            is_active = scheme["id"] == self.active_scheme_id
            tag = "当前方案" if is_active else ("静态" if scheme["static"] else "常规")
            tag_color = BLUE if is_active else MUTED
            box(p, (x+w-94, y+16, 74, 25), "#dbeaff" if is_active else "#f0f4f8", 12)
            text(p, x+w-57, y+34, tag, 11, tag_color, is_active, True)
            desc = f"{scheme['size']} px  ·  " + ("全部静态" if scheme["static"] else "含两组动画")
            text(p, x+20, y+61, desc, 12, MUTED)
            roles = ("arrow-a", "hand", "help", "wait-static" if scheme["static"] else "working")
            for k, role in enumerate(roles):
                src = self.images["working", scheme["size"]] if role == "working" else self.thumb_imgs[scheme["size"], role]
                p.drawImage(QRectF(x+20+k*48, y+72, 38, 38), src)

        box(p, BTN_APPLY, "#134da8" if inside(BTN_APPLY, self.over) else BLUE, 12)
        text(p, BTN_APPLY[0]+BTN_APPLY[2]/2, BTN_APPLY[1]+33, "应用到系统", 16, "#ffffff", True, True)
        for rect, label in [(BTN_RESTORE, "恢复安装前指针"), (BTN_PANEL, "系统指针设置")]:
            box(p, rect, "#f6f9fc" if inside(rect, self.over) else "#ffffff", 12, "#d5e2ee")
            text(p, rect[0]+rect[2]/2, rect[1]+32, label, 14, DARK, True, True)

        box(p, (270, 524, 648, 66), "#ffffff", 12, "#e1e9f1")
        text(p, 288, 551, self.settings_msg, 14, BLUE if self.settings_ok else "#d93829", True)
        text(p, 288, 574, "首次应用自动备份原指针；切回前请确认备份存在。静态版含静态胖鱼阵与固定泡泡。", 12, MUTED)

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
        settings_shot = window.grab()
        window.set_page("trial")
        valid = len(window.handles)==10 and all(not im.isNull() for im in window.images.values())
        valid = valid and not window.grab().isNull() and not settings_shot.isNull()
        cfg = scheme_manager.load_config()
        valid = valid and len(cfg["schemes"]) == 4
        valid = valid and all(src.is_file() for s in cfg["schemes"]
                              for _, src, _ in scheme_manager.scheme_files(cfg, s))
        window.close()
        return 0 if valid else 2
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
