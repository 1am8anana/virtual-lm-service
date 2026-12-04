import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
KIT = ROOT / "virtual-api-service-build-kit"
ZIP = ROOT / "virtual-api-service-build-kit.zip"


def main() -> None:
    paths = [KIT] + sorted(KIT.rglob("*"))
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as kit_zip:
        for path in paths:
            kit_zip.write(path, path.relative_to(ROOT))
    print(f"{ZIP.name}: {len(paths)} entries, {ZIP.stat().st_size} bytes")


if __name__ == "__main__":
    main()
