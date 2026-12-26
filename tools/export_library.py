#!/usr/bin/env python3
"""Copy every finished Agentora song into the music folder Jellyfin reads (TrueNAS, through pve1), tagged for it.

Agentora/<station or "Music Studio">/<title> [<id end>].mp3, artist Agentora, album = station, with cover art.
The originals stay: the radio plays from library/. Re-running copies only new songs. Private photo songs never leave.
Usage: tools/export_library.py [--dry-run] [--check]"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST, DEST = "root@10.0.1.2", "/mnt/MediaShares/Music/Agentora"


def safe(s):
    return re.sub(r'[/\\:*?"<>|\x00-\x1f]', "_", s or "").strip(" .")[:120] or "Untitled"


def wanted(j):
    return j.get("status") == "done" and not j.get("private") and not j.get("photosong")


def target(j, stations):
    album = stations.get(j.get("station")) or ("Agentora Radio" if j.get("source") == "radio" else "Music Studio")
    return album, f"{safe(album)}/{safe(j.get('title'))} [{j['id'][-6:]}].mp3"


def check():
    assert safe("AC/DC: Live?") == "AC_DC_ Live_" and safe("..") == "Untitled"
    assert not wanted({"status": "done", "private": True}) and not wanted({"status": "failed"})
    assert target({"id": "x-abc123", "title": "A", "station": "s"}, {"s": "Rock"}) == ("Rock", "Rock/A [abc123].mp3")


def main():
    stations = {s["id"]: s["name"] for s in (json.loads(f.read_text()) for f in (ROOT / "radio/stations").glob("*/station.json"))}
    there = set(subprocess.run(["ssh", HOST, f"mkdir -p {DEST} && cd {DEST} && find . -name '*.mp3' -printf '%P\\n'"],
                               check=True, capture_output=True, text=True).stdout.splitlines())
    todo = []
    for f in sorted((ROOT / "library").glob("*/job.json")):
        j = json.loads(f.read_text())
        mp3 = f.parent / "song.mp3"
        if wanted(j) and mp3.is_file():
            album, rel = target(j, stations)
            if rel not in there:
                todo.append((j, mp3, album, rel))
    print(f"{len(there)} already there, {len(todo)} to copy")
    if "--dry-run" in sys.argv or not todo:
        return
    with tempfile.TemporaryDirectory(dir=Path.home() / ".cache") as tmp:
        for j, mp3, album, rel in todo:
            out = Path(tmp) / rel
            out.parent.mkdir(exist_ok=True)
            cover = mp3.parent / "cover.jpg"
            cmd = ["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", str(mp3)]
            cmd += ["-i", str(cover), "-map", "0:a", "-map", "1:v", "-disposition:v", "attached_pic"] if cover.is_file() else ["-map", "0:a"]
            tags = {"title": j.get("title") or "Untitled", "artist": "Agentora", "album_artist": "Agentora", "album": album,
                    "date": f"{j['id'][:4]}-{j['id'][4:6]}-{j['id'][6:8]}"}
            for k, v in tags.items():
                cmd += ["-metadata", f"{k}={v}"]
            subprocess.run(cmd + ["-c", "copy", "-id3v2_version", "3", str(out)], check=True)
        subprocess.run(["rsync", "-rt", tmp + "/", f"{HOST}:{DEST}/"], check=True)
    print(f"copied {len(todo)}")


if __name__ == "__main__":
    check()
    if "--check" not in sys.argv:
        main()
