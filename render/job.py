#!/usr/bin/env python3
"""Job render satu shard Asal Rakit. Dipasang otomatis oleh skill render-asal-rakit.

Log repo ini publik: skrip ini tidak mencetak isi file, variabel rahasia, atau
baris kode sumber dari repo privat.
"""
import hashlib, json, os, re, struct, subprocess, sys, time, urllib.request
from pathlib import Path

HOME = Path.home()
BLENDER_DIR = HOME / "blender"
SRC = Path("src")
FRAMES = Path("frames")
OUT = Path("out")


def cfg():
    p = SRC / os.environ["EPISODE_DIR"] / "render" / "render.json"
    if not p.exists():
        die("render.json tidak ditemukan di paket episode")
    return json.loads(p.read_text())


def die(msg):
    print(f"::error::{msg}")
    sys.exit(1)


def out(k, v):
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        f.write(f"{k}={v}\n")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cmd_config():
    c = cfg()
    for k in ("blender_version", "blender_url", "blender_sha256"):
        if not c.get(k):
            die(f"render.json tidak punya {k}")
    out("blender_version", c["blender_version"])
    out("blender_sha256", c["blender_sha256"])
    print(f"Blender {c['blender_version']}, shard {os.environ['SHARD_N']} frame {os.environ['SHARD_S']}-{os.environ['SHARD_E']}")


def cmd_install():
    c = cfg()
    tar = HOME / "blender.tar.xz"
    for attempt in range(3):
        try:
            urllib.request.urlretrieve(c["blender_url"], tar)
            break
        except Exception as e:  # noqa
            print(f"Unduh Blender gagal ({e}), coba lagi")
            time.sleep(10 * (attempt + 1))
    else:
        die("Unduh Blender gagal 3 kali")
    got = sha256(tar)
    if got != c["blender_sha256"].lower():
        die(f"Checksum Blender tidak cocok: {got}")
    BLENDER_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "-xJf", str(tar), "-C", str(BLENDER_DIR), "--strip-components=1"], check=True)
    tar.unlink()


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def safe_tail(text, n=40):
    """Ekor log tanpa baris kode sumber (baris traceback yang menjorok)."""
    lines = [l for l in text.splitlines() if not l.startswith("    ")]
    return "\n".join(lines[-n:])


def cmd_render():
    c = cfg()
    n, s, e = int(os.environ["SHARD_N"]), int(os.environ["SHARD_S"]), int(os.environ["SHARD_E"])
    blender = BLENDER_DIR / "blender"
    ver = subprocess.run([str(blender), "--version"], capture_output=True, text=True).stdout.splitlines()
    if not ver or c["blender_version"] not in ver[0]:
        die(f"Versi Blender tidak cocok: {ver[:1]} vs {c['blender_version']}")
    FRAMES.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    threads = os.cpu_count() or 4
    subs = {
        "blender": str(blender), "root": str(SRC.resolve()), "episode_dir": os.environ["EPISODE_DIR"],
        "start": str(s), "end": str(e), "out_pattern": str((FRAMES / "f_####").resolve()),
        "frames_dir": str(FRAMES.resolve()), "threads": str(threads),
        "seed": str(c.get("seed", 0)), "samples": str(c.get("samples", 48)),
    }
    args = [a.format(**subs) for a in c["render_command"]]
    t0 = time.time()
    p = subprocess.run(args, cwd=SRC, capture_output=True, text=True)
    dt = time.time() - t0
    log = (p.stdout or "") + (p.stderr or "")
    if p.returncode != 0:
        print(safe_tail(log))
        die(f"Blender keluar dengan kode {p.returncode}")
    times = []
    for m in re.finditer(r"Time: (?:(\d+):)?(\d+):(\d+(?:\.\d+)?)", log):
        h = int(m.group(1) or 0)
        times.append(h * 3600 + int(m.group(2)) * 60 + float(m.group(3)))
    if not times:  # Blender 4.x/5.x: "00:11.127  render | Saved: '...'"
        stamps = []
        for m in re.finditer(r"^(?:(\d+):)?(\d+):(\d+\.\d+)\s+\S+\s+\|\s+Saved:", log, re.M):
            stamps.append(int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3)))
        times = [b - a for a, b in zip([0.0] + stamps, stamps)]
    W, H = c["resolution"]
    missing, wrong = [], []
    for f in range(s, e + 1):
        fp = FRAMES / f"f_{f:04d}.png"
        if not fp.exists() or fp.stat().st_size < 1000:
            missing.append(f)
            continue
        if png_size(fp) != (W, H):
            wrong.append(f)
    if missing or wrong:
        print(safe_tail(log))
        die(f"Frame hilang {missing[:10]} / ukuran salah {wrong[:10]}")
    count = e - s + 1
    fps = c["fps"]
    name = f"shard_{n:03d}"
    mp4 = OUT / f"{name}.mp4"
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps), "-start_number", str(s),
        "-i", str(FRAMES / "f_%04d.png"), "-frames:v", str(count), "-c:v", "libx264", "-preset", "medium",
        "-crf", "10", "-pix_fmt", "yuv420p", "-r", str(fps), "-video_track_timescale", str(fps * 512),
        "-movflags", "+faststart", str(mp4)], check=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
                            "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(mp4)],
                           capture_output=True, text=True).stdout.strip()
    if int(probe or 0) != count:
        die(f"Jumlah frame potongan {probe} != {count}")
    bd = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp4), "-vf", "blackframe=amount=98:threshold=12",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
    black = len(re.findall(r"\[Parsed_blackframe", bd))
    meta = {
        "render_id": os.environ["RENDER_ID"], "shard": n, "start": s, "end": e, "frames": count,
        "sha": os.environ["SRC_SHA"], "blender_version": c["blender_version"],
        "render_seconds": round(dt, 1), "seconds_per_frame_avg": round(dt / count, 2),
        "seconds_per_frame_max": round(max(times), 2) if times else None,
        "threads": threads, "near_black_frames": black, "sha256": sha256(mp4),
        "bytes": mp4.stat().st_size, "runner": os.environ.get("RUNNER_NAME"),
    }
    (OUT / f"{name}.json").write_text(json.dumps(meta, indent=1))
    print(f"Shard {n}: {count} frame, {dt/count:.1f} s/frame, potongan {meta['bytes']/1e6:.1f} MB")


if __name__ == "__main__":
    {"config": cmd_config, "install": cmd_install, "render": cmd_render}[sys.argv[1]]()
