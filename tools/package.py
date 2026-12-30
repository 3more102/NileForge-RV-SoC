"""Build a reproducible project ZIP and SHA-256 inventory, excluding build/cache."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
def package(root, output):
    ignored={"build",".git","__pycache__",".pytest_cache"}
    files=sorted(p for p in root.rglob("*") if p.is_file() and not set(p.relative_to(root).parts)&ignored
                 and p.name!="MANIFEST.json" and p.suffix!=".pyc" and p.resolve()!=output.resolve())
    manifest={"project":"NileForge-RV SoC","files":[{"path":p.relative_to(root).as_posix(),
               "bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
    m=root/"MANIFEST.json";m.write_text(json.dumps(manifest,indent=2)+"\n")
    files.append(m)
    with ZipFile(output,"w",compression=ZIP_DEFLATED) as z:
        for p in sorted(files):
            name=f"NileForge-RV-SoC/{p.relative_to(root).as_posix()}"
            info=ZipInfo(name,date_time=(2026,12,30,0,0,0));info.compress_type=ZIP_DEFLATED
            info.external_attr=(0o100644<<16);z.writestr(info,p.read_bytes())
    with ZipFile(output) as z:
        if z.testzip() is not None:raise ValueError("archive CRC failure")
        for f in manifest["files"]:
            data=z.read("NileForge-RV-SoC/"+f["path"])
            assert len(data)==f["bytes"] and hashlib.sha256(data).hexdigest()==f["sha256"]
        assert len(z.namelist())==len(manifest["files"])+1
    print(f"{len(files)} files, {output.stat().st_size} bytes, SHA256 {hashlib.sha256(output.read_bytes()).hexdigest()}")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("output");args=a.parse_args()
    package(Path(__file__).resolve().parents[1],Path(args.output))
