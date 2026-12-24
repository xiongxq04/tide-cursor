"""Assemble the full theme package from theme/ and packaging/."""
import json
import shutil
import zipfile
from pathlib import Path

from build_theme import THEME, ROOT, build, build_schemes

PACK = ROOT / "packaging"


def manifest():
    states = [state["id"] for state in THEME["states"]]
    schemes = []
    for scheme in THEME["schemes"]:
        files = {}
        for state in THEME["states"]:
            role = state["static" if scheme["static"] else "role"]
            spec = THEME["roles"][role]
            suffix = "ani" if spec.get("frames", 1) > 1 else "cur"
            files[state["id"]] = f"{state['id']}.{suffix}"
        schemes.append(dict(id=scheme["id"], name=scheme["name"], files=files))
    return dict(name=THEME["name"], version=THEME["version"], states=states, schemes=schemes)


def package():
    version = THEME["version"]
    name = f"Tide-{version}"
    out = ROOT / "dist" / name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    assets = ROOT / "assets"
    build(assets)
    build_schemes(out / "cursors", assets)
    for script in ("install.ps1", "uninstall.ps1"):
        text = (PACK / script).read_text("utf8")
        (out / script).write_text(text, encoding="utf-8-sig")
    (out / "manifest.json").write_text(
        json.dumps(manifest(), ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    readme = (PACK / "README-install.md").read_text("utf8").replace("{version}", version)
    (out / "README.md").write_text(readme, encoding="utf8")
    shutil.copy2(ROOT / "LICENSE", out / "LICENSE")
    shutil.copy2(ROOT / "docs" / "Tide_states_v1.png", out / "preview.png")
    zip_path = out.parent / f"{name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(out.rglob("*")):
            if path.is_file():
                zf.write(path, Path(name) / path.relative_to(out))
    return out, zip_path


if __name__ == "__main__":
    out, zip_path = package()
    print("Packed", out, "->", zip_path)
