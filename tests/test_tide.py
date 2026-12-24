from pathlib import Path
import winreg
import pytest
from PySide6.QtCore import Qt, QPoint, QPointF, QEvent
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from app import Studio, QApplication, ASSETS, POINTS
from verify import check, check_schemes, read_cur
from build_theme import THEME, build, build_schemes
from cursors import get_cursor, encode_ani


def snapshot():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Cursors") as key:
        return sorted(winreg.EnumValue(key,i) for i in range(winreg.QueryInfoKey(key)[1]))


@pytest.fixture(scope="module")
def app():
    yield QApplication.instance() or QApplication([])


@pytest.fixture
def window(app):
    before=snapshot()
    widget=Studio()
    widget.winId()
    click(widget,492,37)
    assert widget.page=="trial"
    yield widget
    widget.close()
    assert not widget.handles
    assert snapshot()==before


def click(w,x,y):
    QTest.mouseClick(w,Qt.LeftButton,pos=QPoint(round(x*w.width()/960),round(y*w.height()/640)))


def drag(w,x,y,end):
    def at(x):
        return QPoint(round(x*w.width()/960),round(y*w.height()/640))
    QTest.mousePress(w,Qt.LeftButton,pos=at(x))
    QApplication.sendEvent(w,QMouseEvent(QEvent.MouseMove,QPointF(at(end)),QPointF(at(end)),
                                          Qt.NoButton,Qt.LeftButton,Qt.NoModifier))
    QTest.mouseRelease(w,Qt.LeftButton,pos=at(end))


def test_repeatable(tmp_path):
    build(tmp_path/"assets")
    files=sorted(p.name for p in ASSETS.iterdir())
    assert files==sorted(p.name for p in (tmp_path/"assets").iterdir())
    for name in files:
        assert (tmp_path/"assets"/name).read_bytes()==(ASSETS/name).read_bytes()


def test_sizes():
    results=check()
    assert sum(row["frames"] for row in results)==84
    assert sum(row["frames"]*row["ticks_per_frame"] for row in results)==240


def test_schemes(tmp_path):
    out = tmp_path / "schemes"
    written = build_schemes(out, ASSETS)
    assert len(written) == len(THEME["schemes"]) * len(THEME["states"]) == 68
    for scheme in THEME["schemes"]:
        folder = out / scheme["id"]
        assert len(list(folder.iterdir())) == 17
        for state in THEME["states"]:
            role = state["static" if scheme["static"] else "role"]
            spec = THEME["roles"][role]
            suffix = "ani" if spec.get("frames", 1) > 1 else "cur"
            assert (folder / f"{state['id']}.{suffix}").read_bytes() == \
                   (ASSETS / f"{role}-{scheme['size']}.{suffix}").read_bytes()


def test_scheme_check():
    rows = check_schemes()
    assert len(rows) == len(THEME["schemes"]) * len(THEME["states"]) == 68


def test_reject_invalid():
    frame=(ASSETS/"arrow-a-32.cur").read_bytes()
    with pytest.raises(ValueError):
        read_cur(frame,32,[12,2])
    with pytest.raises(ValueError):
        encode_ani([frame,(ASSETS/"hand-32.cur").read_bytes()],5)


@pytest.mark.parametrize("mode",[0,1,2])
@pytest.mark.parametrize("size",[32,48])
def test_targets(window,mode,size):
    w=window
    click(w,55,155+mode*75)
    click(w,65 if size==32 else 155,430)
    for bg in (0,1,2):
        click(w,53+bg*70,540)
        assert (w.mode,w.n,w.bg)==(mode,size,bg)
        click(w,350,270)
        click(w,290,150)
        assert w.misses==1 and w.step==0
        for i in range(10):
            assert w.step==i
            click(w,*w.target())
        assert w.step is None and w.results[w.key()][1]==1


def test_samples(window):
    w=window
    click(w,321,470)
    assert w.followed and get_cursor()==w.handles["hand",32]
    drag(w,510,472,588)
    assert w.selected==(0,5)
    assert get_cursor()==w.handles["text",32]
    click(w,805,460)
    assert get_cursor()==w.handles["working",32]
    drag(w,600,542,741)
    assert abs(w.split-741)<=1
    click(w,101,100)
    assert get_cursor()==w.stock["arrow"]
    for key,mode in [(Qt.Key_B,1),(Qt.Key_S,2),(Qt.Key_A,0)]:
        QTest.keyClick(w,key)
        assert w.mode==mode
    click(w,345,270)
    QTest.keyClick(w,Qt.Key_Escape)
    assert w.step is None
    assert not w.grab().isNull()


def pointer_move(w, x, y):
    pos = QPointF(x*w.width()/960, y*w.height()/640)
    QApplication.sendEvent(w, QMouseEvent(QEvent.MouseMove, pos, pos, Qt.NoButton,
                                            Qt.NoButton, Qt.NoModifier))


@pytest.mark.parametrize("mode", [0, 1, 2])
def test_steady_pointer_no_repaint(window, monkeypatch, mode):
    import app as studio
    w = window
    w.mode = mode
    pointer_move(w, 285, 191)
    expected = w.cursor_at((285, 191))
    assert get_cursor() == expected
    changes, redraws = [], []
    monkeypatch.setattr(w, "update", lambda *rect: redraws.append(rect))
    monkeypatch.setattr(studio, "set_cursor", changes.append)
    for i in range(240):
        pointer_move(w, 300 + 2*i, 189 + i%20)
    assert not changes and not redraws


def test_hover_only_repaints_when_needed(window, monkeypatch):
    w = window
    redraws = []
    monkeypatch.setattr(w, "update", lambda *rect: redraws.append(rect))
    pointer_move(w, 325, 180)
    assert not redraws
    pointer_move(w, 325, 271)
    pointer_move(w, 335, 271)
    assert len(redraws) == 1
    pointer_move(w, 325, 180)
    assert len(redraws) == 2
    for x, role in [(345, "hand"), (550, "text"), (844, "working")]:
        pointer_move(w, x, 460)
        assert get_cursor() == w.handles[role, 32]
    pointer_move(w, 120, 110)
    assert get_cursor() == w.stock["arrow"]
    assert all(len(args) == 1 and args[0].width() < w.width()/2 for args in redraws)
    pointer_move(w, 320, 190)
    from cursors import set_cursor
    set_cursor(w.stock["arrow"])
    pointer_move(w, 321, 191)
    assert get_cursor() == w.handles["arrow-a", 32]
