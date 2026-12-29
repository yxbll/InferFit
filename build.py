"""Assemble only the files in the reviewed distribution manifest."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from inferfit import __version__

ROOT = Path(__file__).resolve().parent
NAME = "InferFit-v" + __version__.removesuffix(".0")
LANGUAGES = ("zh-CN", "en")
GUIDES = ("quickstart", "studio", "api", "windows", "configuration", "benchmark", "cpu", "memory", "threads", "experts", "gguf", "development")


def public_files():
    names = (ROOT/"public-files.txt").read_text(encoding="utf-8").splitlines()
    if len(names)!=len(set(names)):
        raise ValueError("Duplicate public entry")
    forbidden={".git", ".ssh", ".venv", "private", "reports", "releases", "dist",
                   "archive", "evidence", "inferfit-results", "__pycache__"}
    private_suffixes={".csv", ".db", ".gguf", ".jsonl", ".key", ".log", ".pem",
                          ".pfx", ".ppk", ".pyc", ".pyz", ".safetensors", ".sqlite", ".sqlite3", ".zip"}
    for name in names:
        path=ROOT/name
        rel=Path(name)
        if (not path.is_file() or not path.resolve().is_relative_to(ROOT)
                or path.resolve()!=path or path.relative_to(ROOT).as_posix()!=name
                or ".local." in name.lower() or path.name.lower().startswith(".env")
                or forbidden.intersection(part.lower() for part in rel.parts)
                or path.suffix.lower() in private_suffixes
                or (path.suffix.lower()==".json" and not (
                    rel.parent==Path("config") and path.name.endswith(".example.json")))):
            raise ValueError(f"Invalid public entry: {name}")
    return names


def build():
    names=public_files()
    for lang in LANGUAGES:
        expected={f"docs/{lang}/{guide}.md" for guide in ("README", *GUIDES)}
        if not expected.issubset(names):
            raise ValueError(f"Missing guides: {sorted(expected-set(names))}")
    out=ROOT/"dist"
    runtime=out/NAME
    runtime.mkdir(parents=True,exist_ok=True)
    with ZipFile(out/(NAME+"-source.zip"),"w",ZIP_DEFLATED) as source:
        for name in names:
            source.write(ROOT/name,name)
    program=runtime/"InferFit-Auto.pyz"
    with ZipFile(program,"w",ZIP_DEFLATED) as z:
        for name in names:
            if name in ("__main__.py","LICENSE","inferfit/memory_kernel.c") or (
                    name.startswith("inferfit/") and name.endswith(".py")):
                z.write(ROOT/name,name)
    files=[program]
    for lang in LANGUAGES:
        sections=[]
        for guide in ("README", *GUIDES):
            path=Path("docs",lang,guide+".md")
            target=runtime/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes((ROOT/path).read_bytes())
            files.append(target)
            if guide!="README":
                lines=target.read_text(encoding="utf-8").splitlines()
                sections.append("\n".join([lines[0],*lines[3:]]).strip())
        manual=runtime/f"README.{lang}.txt"
        manual.write_text("\n\n".join(sections)+"\n",encoding="utf-8")
        files.append(manual)
    legacy=runtime/"README.txt"
    legacy.write_bytes((runtime/"README.zh-CN.txt").read_bytes())
    files.append(legacy)
    for name in names:
        if name in ("LICENSE","SECURITY.md","THIRD_PARTY.md") or name.startswith("config/") or (
                name.startswith("windows/launchers/") and name.endswith(".cmd")):
            target=runtime/Path(name).name
            raw=(ROOT/name).read_bytes()
            if name.endswith(".cmd"):
                raw=raw.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
            target.write_bytes(raw)
            files.append(target)
    with ZipFile(out/(NAME+".zip"),"w",ZIP_DEFLATED) as z:
        for file in files:
            z.write(file,file.relative_to(runtime))
    print(runtime)


if __name__=="__main__":
    build()
