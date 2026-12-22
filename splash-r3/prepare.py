"""Build a separate local R3 runtime. No inference, network access or project migration."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tarfile
import tempfile

BASE = Path(__file__).resolve().parent
HOME = Path.home()
ROOT = HOME / "Library/Application Support/Qwen4 Splash R3 Public"
SPEC = json.loads((BASE / "configs/inputs.json").read_text())


def verify(path, expected):
    with path.open("rb") as stream:
        value = hashlib.file_digest(stream, "sha256").hexdigest()
    if value != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}")


def replace(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"Expected a single match for {old!r}")
    return s.replace(old, new)


def link_inputs(root, args):
    model = root / "model"
    for key, src, dst in [("model", args.model, model),
                          ("tokenizer-compat", args.compat, model / "tokenizer-compat"),
                          ("draft", args.draft, root / "inco")]:
        dst.mkdir()
        for name, expected in SPEC["files"][key].items():
            source = (src / name).resolve(strict=True)
            verify(source, expected)
            (dst / name).symlink_to(source)
    for name, size in SPEC["shards"].items():
        src = (args.model / name).resolve(strict=True)
        if not src.is_file() or src.stat().st_size != size:
            raise ValueError(f"Wrong shard size for {name}")
        (model / name).symlink_to(src)


def engine(root, archive):
    verify(archive, SPEC["archive_sha256"])
    cli = root / "cli"
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(cli, filter="data")
    app = cli / SPEC["cli"]
    target = app / "server/dialects/openai.py"
    verify(target, SPEC["unmodified"])
    subprocess.run(["/usr/bin/patch", "-p1", "-i", str(BASE / "patches/telemetry.patch")],
                   cwd=app, check=True, stdin=subprocess.DEVNULL)
    verify(target, SPEC["instrumented"])
    compile(target.read_bytes(), target.name, "exec")
    for cached in (target.parent / "__pycache__").glob("openai.*.pyc"):
        cached.unlink()


def configure(root):
    for name in ("home", "data", "cache", "Agent-R3/.opencode"):
        (root / name).mkdir(parents=True)
    for name in ("setup.lock", "sessions.lock", "launcher.lock"):
        (root / name).touch()
    for name, dst in [("opencode.json", "Agent-R3/opencode.json"),
                      ("layer.json", "Agent-R3/.opencode/opencode.json")]:
        shutil.copyfile(BASE / "configs" / name, root / dst)
    for name in ("control.py", "monitor.py", "view.py", "desktop3.py", "index.html",
                 "start.sh", "allowed.txt", "concurrency.txt"):
        text = (BASE / "runtime" / name).read_text()
        if name == "control.py":
            text = replace(text, "runtime=Path.home()/'Library/Application Support/Qwen4 Local Runtime V3'", "runtime=root")
            # No reading another app's credentials or managing its server.
            text = text[:text.index("def native():")] + "def native():return bound(8000)\n" + text[text.index("def mem():"):]
        if name == "desktop3.py":
            text = replace(text, "project=home/'OpenCode-Qwen4-Local' if prod else root/'Agent-R3'", "project=root/'Agent-R3'")
            text = replace(text, "home/'Library/Application Support/OpenCode Qwen4 Lifecycle/launcher.lock'", "root/'launcher.lock'")
            text = replace(text, "if prod and not (root/'lab-mode').exists():", "if not (root/'lab-mode').exists():")
            # First launch or incompatible session database: open this project directly.
            block = text[text.index(" with db() as d:"):text.index(" subprocess.run(['/usr/bin/open','-a'")]
            text = replace(text, block, " try:\n" + "".join(" "+l for l in block.splitlines(True)) + " except sqlite3.Error:pass\n")
        if name.endswith(".py"):
            compile(text,name,"exec")
        (root / name).write_text(text)


def build_apps(root):
    binary = root / "launcher"
    source = (BASE / "macos/Open.m").read_text().replace("Qwen4 Splash R2", ROOT.name).replace("desktop2.py", "desktop3.py")
    subprocess.run(["/usr/bin/clang", "-x", "objective-c", "-fobjc-arc", "-framework", "Cocoa",
                    "-", "-o", str(binary)], input=source, text=True, check=True)
    for action, name in [("desktop3", "Qwen4 R3 OpenCode"), ("view", "Qwen4 R3 Monitor")]:
        app = root / (name + ".app")
        info = dict(CFBundleExecutable="LauncherR3", CFBundleName=name, CFBundlePackageType="APPL",
                    CFBundleIdentifier="local.qwen4.r3public."+action, CFBundleVersion="3",
                    LSUIElement=True, R2Action=action+".py", NSHighResolutionCapable=True)
        (app / "Contents/MacOS").mkdir(parents=True)
        (app / "Contents/Info.plist").write_bytes(plistlib.dumps(info))
        shutil.copy(binary, app / "Contents/MacOS/LauncherR3")
        subprocess.run(["/usr/bin/codesign","--force","-s","-",str(app)],check=True)
        subprocess.run(["/usr/bin/codesign","--verify","--strict",str(app)],check=True)
    binary.unlink()


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("archive","model","draft","compat"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args=parser.parse_args()
    if os.path.lexists(ROOT):
        raise SystemExit("Public runtime exists. Refusing to overwrite.")
    ROOT.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT.parent,prefix=".r3-") as temp:
        new=Path(temp)/"stage"
        new.mkdir()
        configure(new)
        link_inputs(new,args)
        engine(new,args.archive)
        build_apps(new)
        if os.path.lexists(ROOT):
            raise SystemExit("Destination changed. Aborting.")
        new.rename(ROOT)
    print("Staged offline. No services started.", ROOT)


if __name__ == "__main__":
    main()
