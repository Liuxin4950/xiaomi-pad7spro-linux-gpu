#!/usr/bin/env python3
"""Switch the staged tablet release after the desktop has stopped."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ENTRY = ("gpu-run", "gpu-launcher", "run-gpu", "gpu-env")
SETTINGS = {"use_compositing": ("bool", "true"), "vblank_mode": ("string", "xpresent")}
XML = Path("/root/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml")
ANDROID = ["nsenter", "-t", "1", "-m", "--root=/proc/1/root", "--wdns=/", "/system/bin/cmd", "package"]


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def installed():
    rows = subprocess.check_output(ANDROID + ["path", "com.termux.x11"], text=True).splitlines()
    if len(rows) != 1 or not rows[0].startswith("package:/data/app/"):
        raise ValueError("cannot identify installed X11 APK")
    return digest(Path("/proc/1/root" + rows[0][8:]))


def install(path, expected):
    if installed() == expected:
        return
    with path.open("rb") as apk:
        result = subprocess.run(ANDROID + ["install", "-r", "-S", str(path.stat().st_size)],
                                stdin=apk, capture_output=True, text=True)
    if result.returncode or installed() != expected:
        raise RuntimeError("Android install failed: " + result.stdout + result.stderr)


def desktop_stopped():
    for pid in Path("/proc").glob("[0-9]*"):
        try:
            cmd = (pid / "cmdline").read_bytes().split(b"\0", 1)[0].split()
            comm = (pid / "comm").read_text().strip()
            if cmd and cmd[0].rsplit(b"/", 1)[-1] == b"termux-x11":
                return False
            if comm in ("xfce4-session", "xfwm4", "xfconfd") and (pid / "root").samefile("/"):
                return False
        except (FileNotFoundError, ProcessLookupError):
            continue
    return True


def xml_values(raw, updates=None):
    root = ET.fromstring(raw, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    group = root.find("./property[@name='general']")
    if root.get("name") != "xfwm4" or group is None:
        raise ValueError("unexpected XFCE configuration")
    result = {}
    for name in SETTINGS:
        node = group.find(f"./property[@name='{name}']")
        result[name] = (node.get("type"), node.get("value")) if node is not None else None
        if updates is None:
            continue
        wanted = updates[name]
        if wanted is None:
            if node is not None:
                group.remove(node)
        else:
            if node is None:
                node = ET.SubElement(group, "property", name=name)
            node.set("type", wanted[0])
            node.set("value", wanted[1])
    return result if updates is None else ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def write_config(content):
    if XML.read_bytes() == content:
        return
    with tempfile.NamedTemporaryFile(dir=XML.parent, delete=False) as tmp:
        tmp.write(content)
        tmp.flush()
        os.fsync(tmp.fileno())
    path = Path(tmp.name)
    try:
        stat = XML.stat()
        os.chown(path, stat.st_uid, stat.st_gid)
        shutil.copystat(XML, path)
        os.replace(path, XML)
    finally:
        path.unlink(missing_ok=True)


def snapshot_config(path, content):
    if path.exists():
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)


def switch(action, directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    activation = runpy.run_path(str(directory / "activate-release.py"))
    records = (manifest["before"], manifest["candidate"])
    for record in records:
        activation["verify_release"](Path(record["prefix"]))
        if digest(directory / record["apk"]) != record["sha256"]:
            raise ValueError("APK checksum mismatch: " + record["apk"])
    links = {Path("/usr/local/bin") / name: [Path(row["prefix"]) / "bin" / name for row in records]
             for name in ENTRY}
    original_links = {link: link.readlink() for link in links}
    for link, target in original_links.items():
        if target not in links[link]:
            raise ValueError("entry changed: " + str(link))
    initial_sha = installed()
    apk_by_sha = {row["sha256"]: directory / row["apk"] for row in records}
    if initial_sha not in apk_by_sha:
        raise ValueError("installed X11 differs from both staged APKs")
    raw = XML.read_bytes()
    current = xml_values(raw)
    if action == "check":
        print(json.dumps({"apk": initial_sha, "links": {str(k):str(v) for k,v in original_links.items()},
                          "xfwm4": current}, indent=2))
        return
    if not desktop_stopped():
        raise RuntimeError("desktop is running; save work and run bash ~/debian-stop.sh in Termux first")
    saved = directory / "xfwm4-at-switch.xml"
    if not saved.exists() and action == "rollback":
        if initial_sha == records[0]["sha256"] and all(original_links[p] == choices[0] for p, choices in links.items()):
            print("Already on original release")
            return
        raise ValueError("no pre-switch XFCE snapshot")
    snapshot_config(saved, raw)
    before = saved.read_bytes()
    previous = xml_values(before)
    for name, value in current.items():
        if value not in (previous[name], SETTINGS[name]):
            raise ValueError("XFCE property was edited after staging: " + name)
    index = 1 if action == "apply" else 0
    target = records[index]
    wanted = SETTINGS if index else previous
    after = raw if current == wanted else xml_values(raw, wanted)
    # Restore the original file byte-for-byte if the desktop has made no intervening edits.
    if not index and raw == xml_values(before, SETTINGS):
        after = before
    try:
        install(directory / target["apk"], target["sha256"])
        for link, choices in links.items():
            if link.readlink() != choices[index]:
                activation["replace_link"](link, str(choices[index]))
        write_config(after)
        if installed() != target["sha256"] or xml_values(XML.read_bytes()) != wanted or any(
                path.readlink() != choices[index] for path, choices in links.items()):
            raise RuntimeError("post-switch verification failed")
    except Exception:
        write_config(raw)
        for link, original in original_links.items():
            if link.readlink() != original:
                activation["replace_link"](link, str(original))
        install(apk_by_sha[initial_sha], initial_sha)
        raise
    print(action + " verified: " + target["prefix"] + " / " + target["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("apply", "rollback", "check"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    # Lock the directory itself so a read-only check does not create a receipt.
    fd = os.open(args.directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        switch(args.action, args.directory)
    finally:
        os.close(fd)
