"""Copy only the approved model bundle to the read-only Compose mount."""
import json
import re
import shutil

from src.mlops import STORE, ROOT, digest


def stage(store=STORE, target=ROOT / "runtime/models"):
    version = (store / "current.txt").read_text().strip()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-[a-f0-9]{32}", version):
        raise ValueError("Unexpected release pointer")
    folder = store / version
    manifest = json.loads((folder / "manifest.json").read_text())
    files = manifest["sha256"]
    if manifest["version"] != version or not {"pipeline.joblib", "evaluation_policy.json"} <= files.keys():
        raise ValueError("Invalid release manifest")
    for name, checksum in files.items():
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", name) or digest(folder / name) != checksum:
            raise ValueError("Invalid release artifact")
    dest = target / version
    dest.mkdir(parents=True, exist_ok=True)
    for name in [*files, "manifest.json"]:
        out = dest / name
        if not out.exists():
            shutil.copyfile(folder / name, out)
        if digest(out) != digest(folder / name):
            raise ValueError("Staged release differs from source")
    pointer = target / "current.tmp"
    pointer.write_text(version)
    pointer.replace(target / "current.txt")
    print("Staged", version)


if __name__ == "__main__":
    stage()

