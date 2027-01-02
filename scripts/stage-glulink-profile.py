#!/usr/bin/env python3
"""Stage a GluLink profile from raw unpacked outputs into Brown-Dust-2-Asset layout.

All paths and identifiers are passed via CLI arguments (no hardcoded local paths).
Merges into existing glulink/index.json and audio/glulink/index.json so multiple
profiles coexist safely.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import re
import shutil
import struct
import subprocess
import wave
from pathlib import Path

LANG_FIELD_MAP = {
    "ko-KR": "Text",
    "zh-CN": "TextCn",
    "zh-TW": "TextTw",
    "en-US": "TextEn",
    "ja-JP": "TextJp",
}

FORBIDDEN_PATH_RE = re.compile(
    r"(?:[A-Za-z]:\\|/Users/|/home/|Users\\|Codex\\|Gamfs_)", re.I
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Stage and normalize one GluLink profile for Brown-Dust-2-Asset."
    )
    p.add_argument("--profile-id", type=int, required=True, help="Stable positive integer GlulinkProfileTable.Id")
    p.add_argument("--costume-id", required=True, help="Zero-padded costume ID (e.g. 003303)")
    p.add_argument("--name-text-id", required=True, help="Key in localization.names for profile display name")
    p.add_argument("--src", type=Path, required=True, help="Raw unpacked GluLink working directory")
    p.add_argument("--asset-repo", type=Path, required=True, help="Path to Brown-Dust-2-Asset checkout")
    p.add_argument("--stage-out", type=Path, required=True, help="Clean staging output directory")
    p.add_argument("--game-version", required=True, help="Target game version (e.g. 2.42.10)")
    p.add_argument("--catalog-version", required=True, help="Target catalog version (e.g. 2026.12.31.2)")
    p.add_argument("--ja-source", required=True, help="Logical bundle source string for ja-JP normal voice bank")
    p.add_argument("--kr-source", required=True, help="Logical bundle source string for ko-KR normal voice bank")

    ja_group = p.add_mutually_exclusive_group(required=True)
    ja_group.add_argument("--ja-wav-dir", type=Path, help="Directory of pre-extracted ja-JP WAV files")
    ja_group.add_argument("--ja-fsb", type=Path, help="Extracted normal ja-JP FSB5 bank file")

    kr_group = p.add_mutually_exclusive_group(required=True)
    kr_group.add_argument("--kr-wav-dir", type=Path, help="Directory of pre-extracted ko-KR WAV files")
    kr_group.add_argument("--kr-fsb", type=Path, help="Extracted normal ko-KR FSB5 bank file")

    p.add_argument(
        "--vn-copy",
        action="append",
        default=[],
        metavar="SRC_SUBDIR=REPO_REL_DIR",
        help="VN Spine dir under <src>/spine/ to copy/update into canonical repo dir (repeatable)",
    )
    p.add_argument("--avatar-key", default=None, help="Optional avatarKey in assets.faceMedia")
    p.add_argument("--ffmpeg", type=Path, default=None, help="Path to ffmpeg executable (defaults to PATH)")
    p.add_argument("--vgmstream", type=Path, default=None, help="Path to vgmstream-cli executable (defaults to PATH)")
    p.add_argument("--workers", type=int, default=8, help="Parallel audio conversion workers (default: 8)")
    p.add_argument("--clean", action="store_true", help="Remove existing <stage-out>/repo before staging")
    return p.parse_args()


def resolve_tool(explicit: Path | None, names: list[str]) -> Path:
    if explicit is not None:
        if not explicit.is_file():
            raise FileNotFoundError(f"Tool not found: {explicit}")
        return explicit
    for name in names:
        found = shutil.which(name)
        if found:
            return Path(found)
    raise FileNotFoundError(f"Required tool not found in PATH: {', '.join(names)}")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def get_head_hashes(asset_repo: Path) -> dict[str, str]:
    """Return repo-relative paths present in HEAD under ui/ and spine-4.2/."""
    out = subprocess.check_output(
        ["git", "-C", str(asset_repo), "ls-tree", "-r", "HEAD", "ui", "spine-4.2"],
        text=True,
        encoding="utf-8",
    )
    paths: dict[str, str] = {}
    for line in out.splitlines():
        if "\t" not in line:
            continue
        meta, rel = line.split("\t", 1)
        parts = meta.split()
        if len(parts) >= 3:
            paths[rel] = parts[2]
    return paths


def head_blob_matches(asset_repo: Path, rel_path: str, local_file: Path) -> bool:
    try:
        blob = subprocess.check_output(
            ["git", "-C", str(asset_repo), "show", f"HEAD:{rel_path}"],
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        return False
    return sha256_bytes(blob) == sha256_bytes(local_file.read_bytes())


def stage_visual_and_spine(
    src: Path,
    asset_repo: Path,
    repo_out: Path,
    vn_copy_specs: list[str],
    head_paths: dict[str, str],
) -> tuple[dict[str, str], list[str]]:
    copied: list[str] = []

    def copy_file(src_file: Path, rel_dst: str) -> None:
        dst = repo_out / rel_dst
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst)
        copied.append(rel_dst)

    # 1. VideoCall Spine 4.2 rigs -> spine-4.2/videocall/<stem>/
    spine_src = src / "spine"
    if spine_src.is_dir():
        for d in sorted(spine_src.iterdir()):
            if d.is_dir() and d.name.startswith("videocall_"):
                for f in sorted(d.iterdir()):
                    if f.is_file():
                        rel = f"spine-4.2/videocall/{d.name}/{f.name}"
                        if rel not in head_paths or not head_blob_matches(asset_repo, rel, f):
                            copy_file(f, rel)

    # 2. Explicitly requested VN actor Spine 4.2 rigs -> canonical spine-4.2/{char,npc}/<stem>/
    for spec in vn_copy_specs:
        if "=" not in spec:
            raise ValueError(f"Invalid --vn-copy spec (expected SRC_SUBDIR=REPO_REL_DIR): {spec}")
        vn_dir, target_dir = spec.split("=", 1)
        target_dir = target_dir.strip("/")
        src_dir = spine_src / vn_dir
        if not src_dir.is_dir():
            raise FileNotFoundError(f"VN spine source dir not found: {src_dir}")
        for f in sorted(src_dir.iterdir()):
            if f.is_file():
                rel = f"{target_dir}/{f.name}"
                if rel not in head_paths or not head_blob_matches(asset_repo, rel, f):
                    copy_file(f, rel)

    # 3. Media files -> canonical ui/ directories (skip byte-identical files in HEAD)
    media_path_map: dict[str, str] = {}
    media_src = src / "media"
    if media_src.is_dir():
        for f in sorted(media_src.iterdir()):
            if not f.is_file():
                continue
            name = f.name
            if name.startswith("glulink_") or name.startswith("vn-"):
                rel = f"ui/glulink/{name}"
            elif name.startswith("novel_background_"):
                rel = f"ui/novel_background/{name}"
            elif name.startswith("SpecialIllust"):
                rel = f"ui/spec_illust/{name}"
            elif name.startswith("illust_face"):
                rel = f"ui/illust/illust_face/{name}"
            elif name.startswith("illust_npcface"):
                rel = f"ui/illust/illust_npc/{name}"
            else:
                rel = f"ui/glulink/{name}"

            media_path_map[name] = rel
            if rel not in head_paths or not head_blob_matches(asset_repo, rel, f):
                copy_file(f, rel)

    print(f"Staged {len(copied)} visual/spine files (mapped {len(media_path_map)} media refs).")
    return media_path_map, copied


def encode_wav_to_ogg(ffmpeg: Path, wav_path: Path, ogg_path: Path) -> tuple[str, float, int]:
    ogg_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        duration = frames / float(rate) if rate else 0.0
    cmd = [
        str(ffmpeg),
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(wav_path),
        "-vn",
        "-c:a",
        "libvorbis",
        "-q:a",
        "4",
        str(ogg_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {wav_path.name}: {res.stderr}")
    size = ogg_path.stat().st_size
    if size < 500:
        raise RuntimeError(f"Encoded OGG too small ({size} bytes): {ogg_path.name}")
    return wav_path.stem, round(duration, 6), size


def parse_fsb5_names(fsb_path: Path) -> list[str]:
    data = fsb_path.read_bytes()
    if data[:4] != b"FSB5":
        raise RuntimeError(f"Not an FSB5 file: {fsb_path}")
    version, num_samples, shdr_size, name_size, _data_size, _mode = struct.unpack_from(
        "<IIIIII", data, 4
    )
    hdr_size = 60 if version == 1 else 64
    name_table_start = hdr_size + shdr_size
    if name_size == 0:
        raise RuntimeError(f"FSB5 has no name table: {fsb_path}")
    names: list[str] = []
    for i in range(num_samples):
        rel_off = struct.unpack_from("<I", data, name_table_start + i * 4)[0]
        pos = name_table_start + rel_off
        end = data.index(b"\x00", pos)
        names.append(data[pos:end].decode("utf-8"))
    return names


def convert_wav_dir(
    ffmpeg: Path, wav_dir: Path, ogg_dst: Path, label: str, workers: int
) -> dict[str, dict]:
    if not wav_dir.is_dir():
        raise FileNotFoundError(f"{label} WAV dir not found: {wav_dir}")
    wavs = sorted(wav_dir.glob("*.wav"))
    print(f"Converting {len(wavs)} {label} WAVs to OGG...")
    clips: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(encode_wav_to_ogg, ffmpeg, w, ogg_dst / f"{w.stem}.ogg") for w in wavs]
        for fut in concurrent.futures.as_completed(futs):
            stem, dur, size = fut.result()
            clips[stem] = {"file": f"{stem}.ogg", "duration": dur, "bytes": size}
    print(
        f"Converted {len(clips)} {label} OGGs "
        f"({sum(c['bytes'] for c in clips.values()) / 1048576:.2f} MB)."
    )
    return dict(sorted(clips.items()))


def convert_fsb5(
    vgmstream: Path,
    ffmpeg: Path,
    fsb_path: Path,
    ogg_dst: Path,
    tmp_dir: Path,
    label: str,
    workers: int,
) -> dict[str, dict]:
    if "_r18" in fsb_path.name.lower():
        raise RuntimeError(f"Refusing to extract R18 voice bank: {fsb_path.name}")
    names = parse_fsb5_names(fsb_path)
    print(f"Parsed {len(names)} stream names from {label} FSB5.")
    wav_tmp = tmp_dir / f"{label}_wav"
    wav_tmp.mkdir(parents=True, exist_ok=True)
    ogg_dst.mkdir(parents=True, exist_ok=True)

    def one_stream(idx_1based: int, name: str) -> tuple[str, float, int]:
        tmp_wav = wav_tmp / f"{name}.wav"
        ogg_out = ogg_dst / f"{name}.ogg"
        res = subprocess.run(
            [str(vgmstream), "-s", str(idx_1based), "-o", str(tmp_wav), str(fsb_path)],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0 or not tmp_wav.exists():
            raise RuntimeError(f"vgmstream failed on #{idx_1based} {name}: {res.stderr}")
        try:
            return encode_wav_to_ogg(ffmpeg, tmp_wav, ogg_out)
        finally:
            if tmp_wav.exists():
                tmp_wav.unlink()

    clips: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one_stream, i + 1, name) for i, name in enumerate(names)]
        for fut in concurrent.futures.as_completed(futs):
            stem, dur, size = fut.result()
            clips[stem] = {"file": f"{stem}.ogg", "duration": dur, "bytes": size}
    shutil.rmtree(wav_tmp, ignore_errors=True)
    print(
        f"Converted {len(clips)} {label} OGGs "
        f"({sum(c['bytes'] for c in clips.values()) / 1048576:.2f} MB)."
    )
    return dict(sorted(clips.items()))


def load_existing_json(path: Path) -> dict | None:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def build_json_catalogs(
    args: argparse.Namespace,
    repo_out: Path,
    media_path_map: dict[str, str],
    ja_clips: dict[str, dict],
    kr_clips: dict[str, dict],
) -> None:
    pid = args.profile_id
    pid_str = str(pid)
    src = args.src

    tables = json.loads((src / "glulink-actual-tables.json").read_text(encoding="utf-8"))
    loc = json.loads((src / "glulink-localization.json").read_text(encoding="utf-8"))
    tv = json.loads((src / "glulink-timeline-visual.json").read_text(encoding="utf-8"))
    ac = json.loads((src / "glulink-animation-curves.json").read_text(encoding="utf-8"))
    cat = json.loads((src / "catalog.json").read_text(encoding="utf-8"))

    if tables.get("profileId") != pid:
        raise RuntimeError(
            f"glulink-actual-tables.json profileId={tables.get('profileId')} != --profile-id {pid}"
        )

    profile_dir = repo_out / "glulink" / "profiles" / pid_str
    text_dir = profile_dir / "text"
    text_dir.mkdir(parents=True, exist_ok=True)

    # 1. Split localization text into 5 per-language JSONs
    text_files: dict[str, str] = {}
    for lang, field in LANG_FIELD_MAP.items():
        payload = {
            "format": "glulink-text-v1",
            "profileId": pid,
            "gameVersion": args.game_version,
            "language": lang,
            "story": {k: (v.get(field) or "") for k, v in loc["story"].items()},
            "quest": {k: (v.get(field) or "") for k, v in loc["quest"].items()},
            "names": {k: (v.get(field) or "") for k, v in loc["names"].items()},
        }
        (text_dir / f"{lang}.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )
        text_files[lang] = f"glulink/profiles/{pid_str}/text/{lang}.json"

    # 2. Normalize media & spine references to repo-relative forward-slash paths
    def norm_media_dict(d: dict) -> dict:
        out = {}
        for k, v in d.items():
            f = v["file"]
            entry = {
                "file": f,
                "path": media_path_map[f],
                "width": v["width"],
                "height": v["height"],
            }
            if "source" in v:
                entry["source"] = v["source"].replace("\\", "/")
            out[k] = entry
        return out

    def norm_video_spine(v: dict) -> dict:
        stem = v["stem"]
        base = f"spine-4.2/videocall/{stem}"
        return {
            "stem": stem,
            "dir": base,
            "skeleton": f"{base}/{v['skeleton']}",
            "atlas": f"{base}/{v['atlas']}",
            "pages": [f"{base}/{p}" for p in v["pages"]],
            "version": v["version"],
            "source": v["source"].replace("\\", "/"),
        }

    visual_spine_map = {}
    for cid, v in loc["visualSpineByCostume"].items():
        skel_stem = Path(v["skeleton"]).stem
        base = f"spine-4.2/npc/{skel_stem}" if skel_stem.startswith("npc") else f"spine-4.2/char/{skel_stem}"
        visual_spine_map[cid] = {
            "stem": skel_stem,
            "dir": base,
            "skeleton": f"{base}/{v['skeleton']}",
            "atlas": f"{base}/{v['atlas']}",
            "pages": [f"{base}/{p}" for p in v["pages"]],
            "version": v["version"],
            "illustName": v.get("illustName", ""),
            "motions": v.get("motions", []),
            "source": v["source"].replace("\\", "/"),
        }

    ui_media = {
        Path(name).stem: {"file": name, "path": rel}
        for name, rel in sorted(media_path_map.items())
        if rel.startswith("ui/glulink/")
    }

    route = {
        "format": "glulink-profile-route-v1",
        "profileId": pid,
        "gameVersion": args.game_version,
        "catalogVersion": args.catalog_version,
        "startId": tables["startId"],
        "sourceAudit": tables["sourceAudit"],
        "tables": {
            "GlulinkNodeTable": tables["GlulinkNodeTable"],
            "GlulinkMessageTable": tables["GlulinkMessageTable"],
            "GlulinkSelectTable": tables["GlulinkSelectTable"],
        },
        "messageGroupByNode": tables["messageGroupByNode"],
        "dialogByNode": loc["dialogByNode"],
        "selectDialogs": loc["selectDialogs"],
        "spineMotionRows": loc["spineMotionRows"],
        "sceneLayouts": loc["sceneLayouts"],
        "visualCostumeDesign": loc["visualCostumeDesign"],
        "videoCostumeDesign": loc["videoCostumeDesign"],
        "assets": {
            "backgroundMedia": norm_media_dict(loc["backgroundMedia"]),
            "faceMedia": norm_media_dict(loc["faceMedia"]),
            "specialMedia": norm_media_dict(loc["specialMedia"]),
            "uiMedia": ui_media,
            "videoSpine": {k: norm_video_spine(v) for k, v in loc["videoSpine"].items()},
            "videoSpineByNode": {k: norm_video_spine(v) for k, v in loc["videoSpineByNode"].items()},
            "visualSpineByCostume": visual_spine_map,
        },
        "audit": loc["audit"],
    }
    (profile_dir / "route.json").write_text(
        json.dumps(route, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    (profile_dir / "timeline-visual.json").write_text(
        json.dumps(tv, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    (profile_dir / "animation-curves.json").write_text(
        json.dumps(ac, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    norm_cat = {
        "format": "glulink-resource-catalog-v1",
        "profileId": pid,
        "gameVersion": args.game_version,
        "catalogVersion": args.catalog_version,
        "resourceAudit": cat["resourceAudit"],
        "media": [
            {**m, "path": media_path_map.get(m["file"], f"ui/glulink/{m['file']}")}
            for m in cat["media"]
        ],
    }
    (profile_dir / "catalog.json").write_text(
        json.dumps(norm_cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    audio_profile = {
        "format": "glulink-voice-index-v2",
        "profileId": pid,
        "gameVersion": args.game_version,
        "catalogVersion": args.catalog_version,
        "voiceOnly": True,
        "r18Excluded": True,
        "codec": "ogg-vorbis",
        "languages": {
            "ja-JP": {
                "baseDir": f"audio/glulink/ja-JP/{pid_str}",
                "source": args.ja_source.replace("\\", "/"),
                "clipCount": len(ja_clips),
                "clips": ja_clips,
            },
            "ko-KR": {
                "baseDir": f"audio/glulink/ko-KR/{pid_str}",
                "source": args.kr_source.replace("\\", "/"),
                "clipCount": len(kr_clips),
                "clips": kr_clips,
            },
        },
    }
    (profile_dir / "audio.json").write_text(
        json.dumps(audio_profile, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    # 3. Merge into audio/glulink/index.json (preserving existing profiles)
    existing_audio_idx = load_existing_json(args.asset_repo / "audio" / "glulink" / "index.json") or {}
    merged_audio_profiles = dict(existing_audio_idx.get("profiles", {}))
    merged_audio_profiles[pid_str] = {
        "profileId": pid,
        "audioIndex": f"glulink/profiles/{pid_str}/audio.json",
        "languages": {
            "ja-JP": {"baseDir": f"audio/glulink/ja-JP/{pid_str}", "clipCount": len(ja_clips)},
            "ko-KR": {"baseDir": f"audio/glulink/ko-KR/{pid_str}", "clipCount": len(kr_clips)},
        },
    }
    sorted_audio_profiles = dict(sorted(merged_audio_profiles.items(), key=lambda kv: int(kv[0])))
    audio_index = {
        "schemaVersion": 1,
        "gameVersion": args.game_version,
        "catalogVersion": args.catalog_version,
        "codec": "ogg-vorbis",
        "languages": ["ja-JP", "ko-KR"],
        "profiles": sorted_audio_profiles,
    }
    audio_idx_out = repo_out / "audio" / "glulink" / "index.json"
    audio_idx_out.parent.mkdir(parents=True, exist_ok=True)
    audio_idx_out.write_text(json.dumps(audio_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 4. Merge into glulink/index.json (preserving existing profiles)
    name_row = loc["names"][str(args.name_text_id)]
    profile_entry: dict = {
        "id": pid,
        "key": f"profile-{pid_str}",
        "costumeId": args.costume_id,
        "name": {lang: (name_row.get(field) or "") for lang, field in LANG_FIELD_MAP.items()},
        "stats": {
            "nodes": len(tables["GlulinkNodeTable"]),
            "messages": len(tables["GlulinkMessageTable"]),
            "selects": len(tables["GlulinkSelectTable"]),
            "timelines": len(tv["nodes"]),
            "videoSpines": len(loc["videoSpine"]),
            "visualSpines": len(loc["visualSpineByCostume"]),
            "voiceClips": {"ja-JP": len(ja_clips), "ko-KR": len(kr_clips)},
        },
        "files": {
            "route": f"glulink/profiles/{pid_str}/route.json",
            "text": text_files,
            "timelineVisual": f"glulink/profiles/{pid_str}/timeline-visual.json",
            "animationCurves": f"glulink/profiles/{pid_str}/animation-curves.json",
            "audio": f"glulink/profiles/{pid_str}/audio.json",
            "catalog": f"glulink/profiles/{pid_str}/catalog.json",
        },
    }
    if args.avatar_key:
        profile_entry["avatarKey"] = args.avatar_key

    existing_glulink_idx = load_existing_json(args.asset_repo / "glulink" / "index.json") or {}
    existing_profiles = [p for p in existing_glulink_idx.get("profiles", []) if p.get("id") != pid]
    existing_profiles.append(profile_entry)
    existing_profiles.sort(key=lambda p: int(p["id"]))

    glulink_index = {
        "schemaVersion": 1,
        "gameVersion": args.game_version,
        "catalogVersion": args.catalog_version,
        "profiles": existing_profiles,
    }
    glulink_idx_out = repo_out / "glulink" / "index.json"
    glulink_idx_out.parent.mkdir(parents=True, exist_ok=True)
    glulink_idx_out.write_text(json.dumps(glulink_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 5. Audit: ensure zero local/absolute paths in any output JSON
    for jp in sorted(repo_out.rglob("*.json")):
        txt = jp.read_text(encoding="utf-8")
        m = FORBIDDEN_PATH_RE.search(txt)
        if m:
            raise RuntimeError(f"Forbidden local path pattern {m.group(0)!r} found in {jp}")
        print(f"  JSON OK: {jp.relative_to(repo_out)} ({jp.stat().st_size / 1024:.1f} KB)")


def main() -> None:
    args = parse_args()
    if "_r18" in args.ja_source.lower() or "_r18" in args.kr_source.lower():
        raise RuntimeError("Refusing R18 voice source")

    ffmpeg = resolve_tool(args.ffmpeg, ["ffmpeg", "ffmpeg.exe"])
    vgmstream = None
    if args.ja_fsb or args.kr_fsb:
        vgmstream = resolve_tool(args.vgmstream, ["vgmstream-cli", "vgmstream-cli.exe"])

    repo_out = args.stage_out / "repo"
    tmp_dir = args.stage_out / "_tmp"
    if args.clean and repo_out.exists():
        shutil.rmtree(repo_out)
    repo_out.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    head_paths = get_head_hashes(args.asset_repo)
    media_path_map, _ = stage_visual_and_spine(
        args.src, args.asset_repo, repo_out, args.vn_copy, head_paths
    )

    pid_str = str(args.profile_id)
    ja_dst = repo_out / "audio" / "glulink" / "ja-JP" / pid_str
    kr_dst = repo_out / "audio" / "glulink" / "ko-KR" / pid_str

    if args.ja_wav_dir:
        ja_clips = convert_wav_dir(ffmpeg, args.ja_wav_dir, ja_dst, "ja-JP", args.workers)
    else:
        ja_clips = convert_fsb5(vgmstream, ffmpeg, args.ja_fsb, ja_dst, tmp_dir, "ja-JP", args.workers)

    if args.kr_wav_dir:
        kr_clips = convert_wav_dir(ffmpeg, args.kr_wav_dir, kr_dst, "ko-KR", args.workers)
    else:
        kr_clips = convert_fsb5(vgmstream, ffmpeg, args.kr_fsb, kr_dst, tmp_dir, "ko-KR", args.workers)

    if set(ja_clips.keys()) != set(kr_clips.keys()):
        missing_kr = len(set(ja_clips) - set(kr_clips))
        missing_ja = len(set(kr_clips) - set(ja_clips))
        print(f"WARNING voice key diff: ja-only={missing_kr}, kr-only={missing_ja}")

    build_json_catalogs(args, repo_out, media_path_map, ja_clips, kr_clips)
    print(f"\nALL DONE! Profile {args.profile_id} staged cleanly at {repo_out}")


if __name__ == "__main__":
    main()
