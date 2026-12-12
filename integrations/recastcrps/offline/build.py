"""Build the 0.1.0 GEFS offline ZIP from pinned Git objects (Python 3.12)."""
import hashlib
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
SOURCE = "c2fe78046ed66d70b3e3091e872195c207f86f74"
WHEELS = [
    ("d1ded86e362068ee9f83766c032bc848b0e14e3c", "manylinux_2_24_x86_64",
     "3870ee020fe788d9218e25f5e7823770c21b66551b93610b0d3a91a9149a064e"),
    ("c84db8fd40f6025dbb25984f27149dd3212b1a08", "manylinux_2_24_aarch64.manylinux_2_34_aarch64",
     "e91f237fce3bc0c0ff511360be7e890b20e0bf66ca67f4decc7db94db7639966"),
]


def read_blob(commit, path):
    return subprocess.check_output(["git", "show", f"{commit}:integrations/recastcrps/{path}"], cwd=ROOT)


def main():
    files = {"README.md": (ROOT / "README.md").read_bytes(), "LICENSE": read_blob(SOURCE, "LICENSE")}
    paths = ["partial_cycles.py", "extract_lee.py"]
    for storm in ("lee", "milton", "beryl"):
        paths.extend([f"{storm}_gefs.csv", f"{storm}_gefs_partial.csv"])
    for name in paths:
        files["replay/" + name] = read_blob(SOURCE, "replay/" + name)
    for commit, tag, digest in WHEELS:
        name = f"recastcrps-0.1.0-cp312-cp312-{tag}.whl"
        wheel = read_blob(commit, "wheels/" + name)
        if hashlib.sha256(wheel).hexdigest() != digest:
            raise ValueError(f"Digest mismatch for {name}")
        files["wheels/" + name] = wheel
    hashes = " ".join(f"--hash=sha256:{digest}" for _, _, digest in WHEELS)
    files["requirements.txt"] = f"recastcrps==0.1.0 {hashes}\n".encode()
    archive = ROOT / "recastcrps-0.1.0-gefs.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo("recastcrps-gefs/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive.name)


if __name__ == "__main__":
    main()
