"""Install, apply and restore Tide cursor schemes in HKCU. Pure stdlib, sandboxable in tests."""
import json
import os
import shutil
import sys
import winreg
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPI_SETCURSORS = 0x0057


def load_config():
    base = Path(getattr(sys, "_MEIPASS", ROOT))
    cfg_path = (base / "tide.json") if getattr(sys, "frozen", False) else (ROOT / "theme" / "tide.json")
    return json.loads(cfg_path.read_text(encoding="utf-8"))


def assets_dir():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "assets"
    return ROOT / "assets"


def default_root():
    override = os.environ.get("TIDE_HOME")
    if override:
        return Path(override)
    return Path(os.environ["LOCALAPPDATA"]) / "Tide"


def reg_open(path, write=False):
    return winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0,
                          winreg.KEY_READ | (winreg.KEY_WRITE if write else 0))


def read_value(key, name):
    try:
        return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None


def read_item(key, name):
    try:
        return winreg.QueryValueEx(key, name)
    except FileNotFoundError:
        return None, None


def scheme_files(cfg, scheme):
    """Yield (state_id, source_role_path, target_name)."""
    size = scheme["size"]
    roles = cfg["roles"]
    for state in cfg["states"]:
        role = state["static" if scheme["static"] else "role"]
        spec = roles[role]
        suffix = "ani" if spec.get("frames", 1) > 1 else "cur"
        src = assets_dir() / f"{role}-{size}.{suffix}"
        target_name = f"{state['id']}.{suffix}"
        yield state["id"], src, target_name


def refresh_system():
    import ctypes
    ctypes.windll.user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 3)


def current_scheme(root=None, reg_path="Control Panel\\Cursors"):
    cfg = load_config()
    root = Path(root) if root else default_root()
    with reg_open(reg_path) as key:
        arrow = read_value(key, "Arrow") or ""
    base = str(root / cfg["version"] / "cursors").lower()
    arrow_l = arrow.lower()
    for scheme in cfg["schemes"]:
        expected = str(Path(base) / scheme["id"] / "Arrow.cur").lower()
        if arrow_l == expected:
            return scheme["id"]
    return None


def has_backup(root=None):
    root = Path(root) if root else default_root()
    return (root / "backup.json").is_file()


def install_apply(scheme_id, root=None, reg_path="Control Panel\\Cursors", refresh=True):
    cfg = load_config()
    root = Path(root) if root else default_root()
    target = next((s for s in cfg["schemes"] if s["id"] == scheme_id or s["name"] == scheme_id), None)
    if target is None:
        raise ValueError(f"未知方案: {scheme_id}")
    states = [s["id"] for s in cfg["states"]]

    install_dir = root / cfg["version"]
    for scheme in cfg["schemes"]:
        dest_dir = install_dir / "cursors" / scheme["id"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        for _, src, target_name in scheme_files(cfg, scheme):
            if not src.is_file():
                raise FileNotFoundError(str(src))
            shutil.copyfile(src, dest_dir / target_name)

    root.mkdir(parents=True, exist_ok=True)
    backup_path = root / "backup.json"
    if not backup_path.exists():
        with reg_open(reg_path) as key:
            cursors, kinds = {}, {}
            for state in states:
                value, kind = read_item(key, state)
                if value is not None:
                    cursors[state] = value
                    kinds[state] = kind
            snap = {
                "scheme_name": read_value(key, ""),
                "scheme_source": read_value(key, "Scheme Source"),
                "cursors": cursors,
                "kinds": kinds,
            }
        backup_path.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    schemes_reg = reg_path + "\\Schemes"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, schemes_reg, 0, winreg.KEY_WRITE) as sch:
        for scheme in cfg["schemes"]:
            paths = [str(install_dir / "cursors" / scheme["id"] / t)
                     for _, _, t in scheme_files(cfg, scheme)]
            winreg.SetValueEx(sch, scheme["name"], 0, winreg.REG_EXPAND_SZ, ",".join(paths))

    (root / "installed.json").write_text(
        json.dumps({"version": cfg["version"], "schemes": [s["name"] for s in cfg["schemes"]]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    target_dir = install_dir / "cursors" / target["id"]
    by_id = {state: target_name for state, _, target_name in scheme_files(cfg, target)}
    with reg_open(reg_path, write=True) as key:
        for state in states:
            winreg.SetValueEx(key, state, 0, winreg.REG_EXPAND_SZ,
                              str(target_dir / by_id[state]))
        winreg.SetValueEx(key, "Scheme Source", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, target["name"])
    if refresh:
        refresh_system()
    return target["name"]


def restore_original(root=None, reg_path="Control Panel\\Cursors", refresh=True):
    cfg = load_config()
    root = Path(root) if root else default_root()
    states = [s["id"] for s in cfg["states"]]
    backup_path = root / "backup.json"
    restored = False
    if backup_path.exists():
        snap = json.loads(backup_path.read_text(encoding="utf-8"))
        saved = snap.get("cursors", {})
        kinds = snap.get("kinds", {})
        with reg_open(reg_path, write=True) as key:
            for state in states:
                if state in saved:
                    winreg.SetValueEx(key, state, 0, kinds.get(state, winreg.REG_EXPAND_SZ), saved[state])
                else:
                    try:
                        winreg.DeleteValue(key, state)
                    except FileNotFoundError:
                        pass
            if snap.get("scheme_source") is not None:
                winreg.SetValueEx(key, "Scheme Source", 0, winreg.REG_DWORD, int(snap["scheme_source"]))
            else:
                try:
                    winreg.DeleteValue(key, "Scheme Source")
                except FileNotFoundError:
                    pass
            name = snap.get("scheme_name")
            if name:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, name)
            else:
                try:
                    winreg.DeleteValue(key, "")
                except FileNotFoundError:
                    pass
        restored = True
        if refresh:
            refresh_system()

    installed_path = root / "installed.json"
    if installed_path.exists():
        names = json.loads(installed_path.read_text(encoding="utf-8")).get("schemes", [])
    else:
        names = [s["name"] for s in cfg["schemes"]]
    schemes_reg = reg_path + "\\Schemes"
    try:
        with reg_open(schemes_reg, write=True) as sch:
            for name in names:
                try:
                    winreg.DeleteValue(sch, name)
                except FileNotFoundError:
                    pass
    except FileNotFoundError:
        pass
    return restored
