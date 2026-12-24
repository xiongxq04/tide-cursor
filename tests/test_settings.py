"""Settings manager and settings-page UI tests against isolated HKCU keys and temp folders."""
import uuid
import winreg
import pytest
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest

import scheme_manager
from build_theme import THEME
from app import Studio, QApplication, SCHEME_CARDS, BTN_APPLY, BTN_RESTORE, TABS


def click(w, x, y):
    QTest.mouseClick(w, Qt.LeftButton,
                     pos=QPoint(round(x * w.width() / 960), round(y * w.height() / 640)))


def read_snapshot(reg_path):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path) as key:
        out = {}
        i = 0
        while True:
            try:
                name, value, kind = winreg.EnumValue(key, i)
            except OSError:
                break
            out[name] = (value, kind)
            i += 1
        return out


def delete_tree(path):
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_ALL_ACCESS)
    except FileNotFoundError:
        return
    while True:
        try:
            sub = winreg.EnumKey(key, 0)
        except OSError:
            break
        winreg.CloseKey(key)
        delete_tree(path + "\\" + sub)
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_ALL_ACCESS)
    winreg.CloseKey(key)
    winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER, path, winreg.KEY_WOW64_64KEY, 0)


@pytest.fixture
def sandbox(tmp_path):
    base = f"Software\\TidePytest\\{uuid.uuid4().hex}"
    reg_path = base + "\\Cursors"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_WRITE) as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "原自定义方案")
        winreg.SetValueEx(key, "Scheme Source", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "Arrow", 0, winreg.REG_EXPAND_SZ, r"C:\orig\arrow.cur")
        winreg.SetValueEx(key, "Hand", 0, winreg.REG_SZ, r"C:\orig\hand.cur")
        # Wait intentionally absent in original settings: restore must delete it.
    original = read_snapshot(reg_path)
    root = tmp_path / "tide-home"
    yield root, reg_path, original
    delete_tree(base)


def test_manager_apply_switch_restore_roundtrip(sandbox):
    root, reg_path, original = sandbox
    assert scheme_manager.current_scheme(root, reg_path) is None

    scheme_manager.install_apply("tide-48-normal", root, reg_path, refresh=False)
    snap1 = read_snapshot(reg_path)
    assert scheme_manager.has_backup(root)
    backup1 = (root / "backup.json").read_bytes()
    cfg = scheme_manager.load_config()
    assert snap1[""][0] == "潮汐 48 · 常规"
    assert snap1["Scheme Source"] == (1, winreg.REG_DWORD)
    for state in cfg["states"]:
        val, kind = snap1[state["id"]]
        assert kind == winreg.REG_EXPAND_SZ
        path = scheme_manager.Path(val)
        assert path.is_file() and str(path).startswith(str(root))
    assert scheme_manager.current_scheme(root, reg_path) == "tide-48-normal"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path + "\\Schemes") as sch:
        for s in cfg["schemes"]:
            assert winreg.QueryValueEx(sch, s["name"])[0]

    # Switching scheme again must not overwrite the pre-Tide backup.
    scheme_manager.install_apply("tide-32-static", root, reg_path, refresh=False)
    assert (root / "backup.json").read_bytes() == backup1
    assert scheme_manager.current_scheme(root, reg_path) == "tide-32-static"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path) as key:
        app_starting = winreg.QueryValueEx(key, "AppStarting")[0]
    assert app_starting.endswith("AppStarting.cur")

    assert scheme_manager.restore_original(root, reg_path, refresh=False) is True
    restored = read_snapshot(reg_path)
    assert restored == original
    assert scheme_manager.current_scheme(root, reg_path) is None


def test_installed_files_match_release_layout(sandbox):
    root, reg_path, _ = sandbox
    scheme_manager.install_apply("tide-32-normal", root, reg_path, refresh=False)
    pkg = scheme_manager.ROOT / "dist" / f"Tide-{THEME['version']}" / "cursors" / "tide-32-normal"
    inst = root / THEME["version"] / "cursors" / "tide-32-normal"
    for state in THEME["states"]:
        name = f"{state['id']}.cur"
        if state["id"] in ("AppStarting", "Wait"):
            name = f"{state['id']}.ani"
        assert (inst / name).read_bytes() == (pkg / name).read_bytes()


@pytest.fixture(scope="module")
def app():
    yield QApplication.instance() or QApplication([])


def test_settings_ui_apply_and_restore(app, sandbox):
    root, reg_path, original = sandbox
    w = Studio()
    w.settings_root, w.reg_path, w.refresh_cursors = root, reg_path, False
    w.refresh_settings_state()
    assert w.page == "settings"
    try:
        w.show()
        # Select card 3 (index 2 = 48 normal) and click apply.
        r = SCHEME_CARDS[2]
        click(w, r[0] + 40, r[1] + 30)
        assert w.scheme_choice == "tide-48-normal"
        click(w, BTN_APPLY[0] + 50, BTN_APPLY[1] + 25)
        assert w.active_scheme_id == "tide-48-normal"
        assert scheme_manager.current_scheme(root, reg_path) == "tide-48-normal"
        assert "已应用" in w.settings_msg

        # Switch to trial tab and back via real tab buttons.
        click(w, TABS[1][0] + 40, TABS[1][1] + 15)
        assert w.page == "trial"
        click(w, TABS[0][0] + 40, TABS[0][1] + 15)
        assert w.page == "settings"
        assert w.active_scheme_id == "tide-48-normal"

        click(w, BTN_RESTORE[0] + 50, BTN_RESTORE[1] + 25)
        assert w.active_scheme_id is None
        assert "已恢复" in w.settings_msg
        assert read_snapshot(reg_path) == original
    finally:
        w.close()
