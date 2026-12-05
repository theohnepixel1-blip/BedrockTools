import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

VALUE_PATTERN = re.compile(r'^\s*inline\s+constexpr\s+std::string_view\s+(Name|Author|Description|Version)\s*=\s*"((?:\\.|[^"\\])*)";\s*$')
REQUIRED_VALUES = ("Name", "Author", "Description", "Version")
LIBRARY_ENTRY = "libArmorDurabilityStatus.so"

ATLAS_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAABAAAADgCAYAAAAKYeZ4AAABKElEQVR4nO3WW43CUBSF4bUJAnAwwQE4"
    "AAk4QMLgAByAhHEwEsABOEACDvY8FM7hUnqhL52dv0mThvR84WX9qbm7ulyDTqcBAOIAw9uDmbVelbtb"
    "539gzBkAoCeA3L24v+RSu9vd85w/DQo9AADoC5C+DzQr5myH5ocf5kwPAAD+O5B78J3nbLtmh+kBAEAo"
    "IPdg+zhnW9UfpgcAAKGA3IP965xtXn2YHgAAhAJyD87lc7bx+8P0AAAgFJB7oPdzNiv/3d1tWPdS3UUP"
    "AAD6AqQ5Hyt6IEnTkrnzfQAAEApIPfit6YEkLZ6aQA8AAEIBqQfrBj2QpM1dE+gBAEAoIPVg2bAHkvRz"
    "bQI9AAAIBaQeTFr0QJJORg8AAIIBqQejlj2QpIv60IM/Wo7WeS2HIM8AAAAASUVORK5CYII="
)


def ensure_bundled_resource_pack(project_root: Path) -> Path:
    import base64
    pack_root = project_root / "resources" / "minecraft_resource_packs" / "ads_durability_bars"
    tex = pack_root / "textures" / "ui" / "icons" / "durability_bar_atlas.png"
    manifest = pack_root / "manifest.json"
    tex.parent.mkdir(parents=True, exist_ok=True)
    # Prefer assets/durability_bar_atlas.png (source of truth for the .so + levipack)
    asset = project_root / "assets" / "durability_bar_atlas.png"
    if asset.is_file():
        tex.write_bytes(asset.read_bytes())
    elif not tex.is_file():
        tex.write_bytes(base64.b64decode(ATLAS_B64))
    if not manifest.is_file():
        manifest.write_text(
            "{\n"
            '  "format_version": 2,\n'
            '  "header": {\n'
            '    "name": "ADS Durability Bars",\n'
            '    "description": "Durability bar atlas for Armor Durability Status",\n'
            '    "uuid": "a1b2c3d4-e5f6-4789-a012-3456789abcde",\n'
            '    "version": [1, 0, 0],\n'
            '    "min_engine_version": [1, 21, 0]\n'
            "  },\n"
            '  "modules": [\n'
            "    {\n"
            '      "type": "resources",\n'
            '      "uuid": "b2c3d4e5-f6a7-4890-b123-456789abcdef",\n'
            '      "version": [1, 0, 0]\n'
            "    }\n"
            "  ]\n"
            "}\n"
        )
    return pack_root


def parse_version(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = VALUE_PATTERN.match(line)
        if match:
            values[match.group(1)] = bytes(match.group(2), "utf-8").decode("unicode_escape")
    missing = [name for name in REQUIRED_VALUES if not values.get(name)]
    if missing:
        raise ValueError("Missing version metadata: " + ", ".join(missing))
    return values


def build_manifest(values: dict[str, str]) -> dict[str, object]:
    return {
        "type": "preload-native",
        "name": values["Name"],
        "author": values["Author"],
        "description": values["Description"],
        "version": values["Version"],
        "entry": LIBRARY_ENTRY,
        "icon": "icon.png",
        "overwrite_files": ["icon.png", "resources/minecraft.ttf"],
        "overwrite_folders": ["resources/minecraft_resource_packs"],
    }


def write_package(library: Path, icon: Path, font: Path, version_header: Path, output: Path) -> None:
    if not library.is_file():
        raise FileNotFoundError(f"Library not found: {library}")
    if not icon.is_file():
        raise FileNotFoundError(f"Icon not found: {icon}")
    if not font.is_file():
        raise FileNotFoundError(f"Font not found: {font}")
    if not version_header.is_file():
        raise FileNotFoundError(f"Version header not found: {version_header}")

    manifest = build_manifest(parse_version(version_header))
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    manifest_bytes = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr("manifest.json", manifest_bytes)
        archive.write(library, LIBRARY_ENTRY)
        archive.write(icon, "icon.png")
        archive.write(font, "resources/minecraft.ttf")
        project_root = Path(__file__).resolve().parent.parent
        pack_root = ensure_bundled_resource_pack(project_root)
        for path in sorted(pack_root.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(project_root).as_posix())

    with zipfile.ZipFile(output, "r") as archive:
        names = set(archive.namelist())
        required = {"manifest.json", LIBRARY_ENTRY, "icon.png", "resources/minecraft.ttf",
                    "resources/minecraft_resource_packs/ads_durability_bars/manifest.json",
                    "resources/minecraft_resource_packs/ads_durability_bars/textures/ui/icons/durability_bar_atlas.png"}
        missing = required - names
        if missing:
            raise RuntimeError(f"Missing package entries: {sorted(missing)}")
        parsed = json.loads(archive.read("manifest.json"))
        if parsed != manifest:
            raise RuntimeError("Manifest verification failed")
        if archive.getinfo(LIBRARY_ENTRY).file_size != library.stat().st_size:
            raise RuntimeError("Library verification failed")
        if archive.getinfo("icon.png").file_size != icon.stat().st_size:
            raise RuntimeError("Icon verification failed")
        if archive.getinfo("resources/minecraft.ttf").file_size != font.stat().st_size:
            raise RuntimeError("Font verification failed")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--library", required=True, type=Path)
    parser.add_argument("--icon", required=True, type=Path)
    parser.add_argument("--font", required=True, type=Path)
    parser.add_argument("--version-header", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        write_package(args.library.resolve(), args.icon.resolve(), args.font.resolve(), args.version_header.resolve(), args.output.resolve())
    except Exception as error:
        print(error, file=sys.stderr)
        return 1
    print(args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
