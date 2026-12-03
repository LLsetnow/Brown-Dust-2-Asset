"""Export Unity Addressables skill timelines as BD2ModPreview scenes."""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import re
import struct
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import UnityPy


BUNDLE_OPTIONS = '{"m_Hash":'.encode("utf-16-le")
PREFIX = "common-cutscenes-character_assets_cutscenes/character/"
TRACK_SETTINGS = (
    "customDuration", "useBlendDuration", "mixDuration", "holdPrevious", "alpha",
    "attachmentThreshold", "drawOrderThreshold", "eventThreshold",
    "dontEndWithClip", "endMixOutDuration",
)
TRANSFORMS = {
    1: ("m_LocalPosition", "xyz"),
    2: ("m_LocalRotation", "xyzw"),
    3: ("m_LocalScale", "xyz"),
    4: ("localEulerAnglesRaw", "xyz"),
}
PROPERTIES = (
    ["m_IsActive", "m_Enabled", "m_Alpha"]
    + [f"m_LocalPosition.{axis}" for axis in "xyz"]
    + [f"m_Color.{axis}" for axis in "rgba"]
    + [f"m_UVRect.{axis}" for axis in ("x", "y", "width", "height")]
    + [
        f"{base}.{axis}"
        for base in ("m_AnchoredPosition", "m_SizeDelta", "m_AnchorMin", "m_AnchorMax", "m_Pivot")
        for axis in "xy"
    ]
)


def crc(value: str) -> int:
    return zlib.crc32(value.encode("utf-8"))


ATTRIBUTE = {crc(value): value for value in PROPERTIES}


def timing(clip: dict) -> dict:
    return {
        "start": clip["m_Start"], "duration": clip["m_Duration"],
        "clipIn": clip["m_ClipIn"], "speed": clip["m_TimeScale"],
    }


def span(clip: dict) -> dict:
    return {"start": clip["m_Start"], "duration": clip["m_Duration"]}


def quat_to_euler_zxy(q: dict) -> dict:
    """Convert a Unity quaternion to Unity ZXY Euler angles in degrees."""
    x, y, z, w = q["x"], q["y"], q["z"], q["w"]
    sin_x = max(-1.0, min(1.0, 2.0 * (w * x - y * z)))
    ex = math.asin(sin_x)
    if abs(sin_x) < 0.999999:
        ey = math.atan2(2.0 * (x * z + w * y), 1.0 - 2.0 * (x * x + y * y))
        ez = math.atan2(2.0 * (x * y + w * z), 1.0 - 2.0 * (x * x + z * z))
    else:
        ey = math.atan2(-2.0 * (x * z - w * y), 1.0 - 2.0 * (y * y + z * z))
        ez = 0.0
    return {
        "x": math.degrees(ex),
        "y": math.degrees(ey),
        "z": math.degrees(ez),
    }


def catalog_bundles(catalog_path: Path, cache_roots: list[Path], install_aa: Path, targets: list[str]):
    catalog = json.loads(catalog_path.read_text(encoding="utf-8-sig"))
    raw_entries = base64.b64decode(catalog["m_EntryDataString"])
    extra = base64.b64decode(catalog["m_ExtraDataString"])
    count, = struct.unpack_from("<I", raw_entries)
    if len(raw_entries) != 4 + count * 28:
        raise ValueError(f"Unsupported Addressables catalog entry layout: {catalog_path}")
    entries = list(struct.iter_unpack("<7i", raw_entries[4:]))
    names = [catalog["m_InternalIds"][entry[0]].replace("\\", "/") for entry in entries]
    targets_by_prefab = {f"cutscene{ident}.prefab": ident for ident in targets}
    dependency_targets = defaultdict(set)
    for name, entry in zip(names, entries):
        ident = targets_by_prefab.get(name.rsplit("/", 1)[-1].lower())
        if ident and entry[2] >= 0:
            dependency_targets[entry[2]].add(ident)

    buckets = base64.b64decode(catalog["m_BucketDataString"])
    bucket_count, = struct.unpack_from("<I", buckets)
    dependencies = defaultdict(set)
    offset = 4
    for index in range(bucket_count):
        _, size = struct.unpack_from("<2i", buckets, offset)
        offset += 8
        if index in dependency_targets:
            for value in struct.unpack_from(f"<{size}i", buckets, offset):
                dependencies[names[value]].update(dependency_targets[index])
        offset += 4 * size
    if offset != len(buckets):
        raise ValueError("Unsupported Addressables catalog dependency layout")

    for raw, entry in zip(names, entries):
        name = raw.rsplit("/", 1)[-1]
        remote = raw.startswith("{BDNetwork.CdnInfo.Info}")
        if remote:
            name = raw.split("/", 4)[-1]
        extra_index = entry[4]
        if not (name.startswith(PREFIX) or raw in dependencies):
            continue
        if not name.endswith(".bundle") or extra_index < 0:
            continue
        start = extra.find(BUNDLE_OPTIONS, extra_index, extra_index + 300)
        if start < 4:
            continue
        size, = struct.unpack_from("<I", extra, start - 4)
        options = json.loads(extra[start:start + size].decode("utf-16-le"))
        h = options["m_Hash"]
        b = options["m_BundleName"]
        if not all(re.fullmatch("[a-f0-9]{32}", item) for item in (h, b)):
            local = install_aa / Path(name).name
            if remote:
                raise ValueError(f"Invalid catalog bundle keys: {name}")
            if local.is_file():
                yield {
                    "id": name,
                    "hash": hashlib.sha256(local.read_bytes()).hexdigest(),
                    "file": local,
                    "targets": dependencies[raw],
                }
            continue
        candidates = [root / b / h / "__data" for root in cache_roots]
        if not remote:
            candidates.insert(0, install_aa / Path(name).name)
        cached = next((p for p in candidates if p.is_file()), None)
        yield {"id": name, "hash": h, "file": cached, "targets": dependencies[raw]}


def save_bytes(output: Path, relative: str, content: bytes):
    path = output / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def save_json(path: Path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(content, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


TREE_CACHE: dict[tuple[str, int], dict] = {}


def read_tree(obj) -> dict:
    if not obj:
        return {}
    key = (obj.assets_file.name, obj.path_id)
    if key not in TREE_CACHE:
        TREE_CACHE[key] = obj.read_typetree()
    return TREE_CACHE[key]


def bundle_names(path: Path) -> list[str]:
    """Read UnityFS directory entry names without decompressing bundle payloads."""
    from UnityPy.helpers import CompressionHelper

    def cstring(file):
        data = bytearray()
        while (byte := file.read(1)) not in (b"", b"\0"):
            data.extend(byte)
        if not byte:
            raise ValueError(f"Truncated UnityFS header: {path}")
        return data.decode("utf-8")

    with path.open("rb") as f:
        if cstring(f) != "UnityFS":
            return []
        version, = struct.unpack(">I", f.read(4))
        cstring(f)
        cstring(f)
        _, compressed_size, size, flags = struct.unpack(">Q3I", f.read(20))
        if version >= 7:
            f.seek((f.tell() + 15) // 16 * 16)
        if flags & 0x80:  # ArchiveFlags.BlocksInfoAtTheEnd
            f.seek(-compressed_size, 2)
        compressed = f.read(compressed_size)
    codec = flags & 0x3F
    if codec == 0:
        info = compressed
    elif codec == 1:
        info = CompressionHelper.decompress_lzma(compressed)
    elif codec in (2, 3):
        info = CompressionHelper.decompress_lz4(compressed, size)
    else:
        return []
    if len(info) != size:
        raise ValueError(f"Invalid UnityFS blocks info: {path}")
    block_count, = struct.unpack_from(">I", info, 16)
    start = 20 + block_count * 10
    count, = struct.unpack_from(">I", info, start)
    start += 4
    names = []
    for _ in range(count):
        start += 20
        end = info.index(0, start)
        names.append(info[start:end].decode("utf-8"))
        start = end + 1
    return names


class BundleSet:
    def __init__(self, rows: list[dict], main: dict):
        self.files = {}
        self.provenance = {}
        self.lazy = {}
        self.environment = UnityPy.Environment()
        self.load(main)
        for row in rows:
            if not row["file"] or row == main:
                continue
            for name in bundle_names(row["file"]):
                self.lazy[name] = row

    def load(self, row: dict):
        bundle = self.environment.load_file(str(row["file"]))
        for file in bundle.files.values():
            if isinstance(getattr(file, "objects", None), dict) and file.objects:
                self.files[file.name] = file
                self.provenance[file.name] = row

    def deref(self, owner, ref):
        if not ref or not ref.get("m_PathID"):
            return None
        asset_file = owner.assets_file
        if ref["m_FileID"]:
            external = asset_file.externals[ref["m_FileID"] - 1].path
            name = external.replace("\\", "/").rsplit("/", 1)[-1]
            if name not in self.files and name in self.lazy:
                self.load(self.lazy[name])
            asset_file = self.files.get(name)
        return asset_file.objects.get(ref["m_PathID"]) if asset_file else None

    def field(self, owner, key: str):
        return self.deref(owner, read_tree(owner).get(key))

    def source(self, obj) -> dict:
        row = self.provenance[obj.assets_file.name]
        return {"id": row["id"], "hash": row["hash"]}


def stream_keys(data, count: int):
    binary = struct.pack(f"<{len(data)}I", *data)
    curves = [[] for _ in range(count)]
    offset = 0
    while offset < len(binary):
        time, keys = struct.unpack_from("<fi", binary, offset)
        offset += 8
        if not 0 <= keys <= count or offset + 20 * keys > len(binary):
            raise ValueError(f"Invalid streamed animation frame at byte {offset}")
        for _ in range(keys):
            index, a, b, c, value = struct.unpack_from("<i4f", binary, offset)
            offset += 20
            if not 0 <= index < count:
                raise ValueError(f"Invalid streamed animation channel {index}")
            if math.isfinite(time) and -1e30 < time < 1e30:
                curves[index].append(
                    {"time": time, "value": value, "coefficients": [a, b, c, value]}
                )
    return curves


def dense_keys(dense: dict):
    count = dense["m_CurveCount"]
    frames = dense["m_FrameCount"]
    rate = dense["m_SampleRate"]
    values = dense["m_SampleArray"]
    if len(values) != frames * count or (count and rate <= 0):
        raise ValueError("Invalid dense animation sample array")
    result = []
    for channel in range(count):
        keys = []
        for i in range(frames):
            value = values[i * count + channel]
            speed = (values[(i + 1) * count + channel] - value) * rate if i + 1 < frames else 0
            keys.append(
                {
                    "time": dense["m_BeginTime"] + i / rate,
                    "value": value,
                    "coefficients": [0, 0, speed, value],
                }
            )
        result.append(keys)
    return result


def clip_curves(clip, paths: dict[int, str], window: dict, warnings):
    tree = read_tree(clip)
    muscle = tree["m_MuscleClip"]
    data = muscle["m_Clip"]["data"]
    streamed = data["m_StreamedClip"]
    values = [{"keys": keys} for keys in stream_keys(streamed["data"], streamed["curveCount"])]
    values.extend({"keys": keys} for keys in dense_keys(data["m_DenseClip"]))
    values.extend({"keys": [], "constant": value} for value in data["m_ConstantClip"]["data"])
    properties = []
    for binding in tree["m_ClipBindingConstant"]["genericBindings"]:
        code = binding["attribute"]
        if binding["typeID"] in (4, 224) and code in TRANSFORMS:
            base, axes = TRANSFORMS[code]
            names = [f"{base}.{axis}" for axis in axes]
        else:
            names = [ATTRIBUTE.get(code)]
        properties.extend((binding, name) for name in names)
    if len(properties) != len(values):
        raise ValueError(
            f"{clip.peek_name()}: {len(properties)} serialized bindings for {len(values)} channels"
        )
    for (binding, prop), value in zip(properties, values):
        node_path = paths.get(binding["path"])
        if node_path is None:
            warnings["unresolved_curve_paths"][str(binding["path"])] += 1
            continue
        if not prop:
            warnings["unsupported_curve_attributes"][f'{binding["typeID"]}/{binding["attribute"]}'] += 1
            continue
        if not value["keys"] and "constant" not in value:
            raise ValueError(f"{clip.peek_name()}: missing keys for {node_path} {prop}")
        yield {"path": node_path, "property": prop, **window, **value}


def spine_has_animation(raw_bytes: bytes, is_json: bool, name: str) -> bool:
    if is_json:
        data = json.loads(raw_bytes.decode("utf-8-sig"))
        return name in (data.get("animations") or {})
    encoded = name.encode("utf-8")
    n = len(encoded) + 1
    prefix = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            prefix.append(byte | 0x80)
        else:
            prefix.append(byte)
            break
    return bytes(prefix) + encoded in raw_bytes


def textasset_bytes(obj) -> bytes:
    payload = obj.read().m_Script
    return payload.encode("utf-8", "surrogateescape") if isinstance(payload, str) else bytes(payload)


def fp2(value, default):
    return {key: value[key] for key in ("x", "y")} if value else dict(zip(("x", "y"), default))


def output_texture(output: Path, ident: str, obj, bundles: BundleSet, texture_cache: dict):
    key = (obj.assets_file.name, obj.path_id)
    if key in texture_cache:
        return texture_cache[key]
    texture = obj.read()
    if obj.type.name == "Sprite":
        rd = read_tree(obj)["m_RD"]
        bundles.deref(obj, rd["texture"])
        if rd.get("alphaTexture", {}).get("m_PathID"):
            bundles.deref(obj, rd["alphaTexture"])
        image = texture.image
        name = obj.peek_name()
        repeat = False
    else:
        image = texture.image
        name = obj.peek_name()
        settings = getattr(texture, "m_TextureSettings", None)
        repeat = getattr(settings, "m_WrapU", None) == 0 or getattr(settings, "m_WrapV", None) == 0
    raw = io.BytesIO()
    image.save(raw, format="WEBP", quality=90, method=6)
    content = raw.getvalue()
    digest = hashlib.sha256(content).hexdigest()
    normalized = re.sub(r"[^A-Za-z0-9_.-]+", "_", name or str(obj.path_id)).strip("._")
    enc = io.BytesIO()
    image.save(enc, format="PNG")
    local = f"spine-4.2/cutscenes/cutscene_char{ident}/bg/{normalized}.png"
    match = output / local
    if match.exists() and match.read_bytes() != enc.getvalue():
        local = local[:-4] + f"_{digest[:10]}.png"
    save_bytes(output, local, enc.getvalue())
    webp = f"backgrounds/cutscene/{digest}.webp"
    save_bytes(output, webp, content)
    record = {
        "hash": digest, "width": image.width, "height": image.height, "bytes": len(content),
        "png": local, "webp": webp, "source": bundles.source(obj), "assetKey": name,
    }
    if repeat:
        record["repeat"] = True
    texture_cache[key] = record
    return record


def export_cutscene(ident: str, revision: int, rows: list[dict], output: Path):
    TREE_CACHE.clear()
    groups = [
        r for r in rows
        if ident in r["targets"] or re.search(fr"/char{ident}(?:/|_|[.]bundle$)", r["id"])
    ]
    main = [
        r for r in groups
        if re.fullmatch(fr"{PREFIX}char{ident}(?:_[a-f0-9]{{32}})?[.]bundle", r["id"])
    ]
    if len(main) != 1 or not main[0]["file"]:
        raise ValueError(f"{ident}: expected one cached main cutscene bundle")
    b = BundleSet(groups, main[0])
    main_files = [f for cab, f in b.files.items() if b.provenance[cab] == main[0]]
    objects = [o for f in main_files for o in f.objects.values()]
    roots = [
        o for o in objects
        if o.type.name == "GameObject" and (o.peek_name() or "").lower() == f"cutscene{ident}"
    ]
    if len(roots) != 1:
        raise ValueError(f"{ident}: expected one official cutscene root, found {len(roots)}")
    root = roots[0]
    directors = [
        (o, b.field(o, "m_PlayableAsset"))
        for o in objects if o.type.name == "PlayableDirector"
    ]
    directors = [(o, p) for o, p in directors if p and p.peek_name() == f"Char{ident}"]
    if len(directors) != 1:
        raise ValueError(f"{ident}: expected one director bound to Char{ident}")
    director, playable = directors[0]
    dt = read_tree(director)
    timeline = read_tree(playable)
    warnings = defaultdict(Counter)
    nodes, indices, parents = [], {}, {}
    graphic_by_node = {}
    texture_cache = {}
    asset_check = {}
    settings_by_node = {}

    def walk(go, parent=-1, parent_path="", inside_skeleton=False):
        gt = read_tree(go)
        components = [b.deref(go, c["component"]) for c in gt["m_Component"]]
        components = [o for o in components if o]
        transform = next(o for o in components if o.type.name in ("Transform", "RectTransform"))
        tr = read_tree(transform)
        path = (parent_path + "/" if parent_path else "") + gt["m_Name"] if parent >= 0 else ""
        index = len(nodes)
        indices[go.path_id] = index
        parents[index] = parent
        q = tr["m_LocalRotation"]
        euler = quat_to_euler_zxy(q)
        node = {
            "path": path, "parent": parent, "active": bool(gt["m_IsActive"]),
            "position": fp2(tr.get("m_AnchoredPosition") or tr["m_LocalPosition"], (0, 0)),
            "scale": tr["m_LocalScale"], "size": fp2(tr.get("m_SizeDelta"), (0, 0)),
            "pivot": fp2(tr.get("m_Pivot"), (0.5, 0.5)),
            "anchorMin": fp2(tr.get("m_AnchorMin"), (0.5, 0.5)),
            "anchorMax": fp2(tr.get("m_AnchorMax"), (0.5, 0.5)),
            "color": dict.fromkeys("rgba", 1), "texture": None, "skeleton": False,
            "rotation": euler["z"], "quaternion": q, "euler": euler,
            "depth": tr["m_LocalPosition"]["z"],
        }
        nodes.append(node)
        for component in components:
            kind = component.type.name
            if kind == "CanvasGroup":
                value = read_tree(component)
                node["groupAlpha"] = value["m_Alpha"] if value["m_Enabled"] else 1
                node["ignoreParentGroups"] = bool(value["m_IgnoreParentGroups"])
            if kind != "MonoBehaviour" or inside_skeleton:
                continue
            try:
                data = read_tree(component)
            except (ValueError, KeyError):
                continue
            if "skeletonDataAsset" in data:
                graphic_by_node[index] = component
                node["skeleton"] = True
                node["color"] = data.get("m_Color", node["color"])
                continue
            if "m_Color" not in data or not any(k in data for k in ("m_Texture", "m_Sprite")):
                continue
            if not (node["size"]["x"] or node["size"]["y"]
                    or node["anchorMin"] != node["anchorMax"]):
                continue
            ref = data.get("m_Texture") or data.get("m_Sprite")
            tex = b.deref(component, ref)
            if tex and tex.type.name == "Sprite" and data.get("m_Type") == 1:
                border = read_tree(tex).get("m_Border") or {}
                if any(border.get(axis, 0) > 0 for axis in ("x", "y", "z", "w")):
                    warnings["skipped_sliced_images"][path] += 1
                    continue
            if tex and tex.type.name in ("Texture2D", "Sprite"):
                record = output_texture(output, ident, tex, b, texture_cache)
                node["texture"] = record["hash"]
            elif not ref or not ref.get("m_PathID"):
                node["solid"] = True
            else:
                warnings["unresolved_background_nodes"][path] += 1
                continue
            node["color"] = data["m_Color"]
            node["enabled"] = bool(data["m_Enabled"])
            if "m_UVRect" in data:
                node["uvRect"] = data["m_UVRect"]
            material = b.field(component, "m_Material")
            if material:
                label = (material.peek_name() or "").lower()
                if "additive" in label or re.search(r"(?:^|\W)add(?:\W|$)", label):
                    node["blend"] = "additive"
                if "multiply" in label:
                    node["blend"] = "multiply"
            elif data.get("m_Material", {}).get("m_PathID"):
                warnings["unresolved_materials"][path] += 1
        for ref in tr["m_Children"]:
            child = b.deref(transform, ref)
            child_go = b.field(child, "m_GameObject") if child else None
            if child_go:
                walk(child_go, index, path, inside_skeleton or node["skeleton"])

    walk(root)
    track_bindings = {
        x["key"]["m_PathID"]: x["value"]
        for x in dt["m_SceneBindings"]
        if x["key"]["m_FileID"] == 0
    }
    exposed = dt.get("m_ExposedReferences", {}).get("m_References", [])
    exposed = {str(pair[0]): pair[1] for pair in exposed}
    tracks, curves, activation_by_node, fmod = [], [], defaultdict(list), []
    all_ends = []
    asset_refs = {}
    primary = f"cutscene_char{ident}"
    texture_info = {}

    def relative_paths(subroot: int) -> dict[int, str]:
        prefix = nodes[subroot]["path"]
        results = {}
        for node in nodes:
            full = node["path"]
            if full == prefix:
                results[0] = full
            elif not prefix or full.startswith(prefix + "/"):
                tail = full[len(prefix) + 1:] if prefix else full
                h = crc(tail)
                if h in results and results[h] != full:
                    raise ValueError(f"Ambiguous prefab path: {tail}")
                results[h] = full
        return results

    def register_skeleton(node: int, graphic):
        skeleton = b.field(graphic, "skeletonDataAsset")
        if not skeleton:
            raise ValueError(f"{ident}: missing SkeletonDataAsset for {nodes[node]['path']}")
        skeleton_id = (skeleton.assets_file.name, skeleton.path_id)
        if skeleton_id not in asset_refs:
            raw_text = b.field(skeleton, "skeletonJSON")
            if not raw_text:
                raise ValueError(f"{ident}: missing Spine binary for {skeleton.peek_name()}")
            filename = re.sub(r"[.](bytes|txt)$", "", raw_text.peek_name(), flags=re.I)
            filename = re.sub(r"[.]skel$", "", filename, flags=re.I)
            if not re.fullmatch("[A-Za-z0-9_-]+", filename):
                raise ValueError(f"Unsafe Spine asset key: {filename}")
            asset_bundle = b.source(skeleton)["id"]
            bundle_asset = re.match(r"(.+)_[a-f0-9]{32}[.]bundle$", asset_bundle.rsplit("/", 1)[-1])
            is_primary = filename == primary and (bundle_asset is None or bundle_asset[1] == primary)
            directory = primary if is_primary or filename != primary else bundle_asset[1]
            rel = f"spine-4.2/cutscenes/{directory}/{filename}"
            key = "" if is_primary else f"additional-{len(asset_refs)}"
            settings = read_tree(skeleton)
            raw_bytes = textasset_bytes(raw_text)
            is_json = (raw_text.peek_name() or "").lower().endswith((".json", ".json.txt"))
            asset_refs[skeleton_id] = (key, rel, settings, raw_bytes, is_json)
            asset_check[key] = rel
        key, rel, settings, raw_bytes, is_json = asset_refs[skeleton_id]
        if key:
            nodes[node]["asset"] = key
            settings_by_node[key] = {"scale": settings["scale"], "path": rel}
        nodes[node]["defaultMix"] = settings.get("defaultMix", 0)
        nodes[node]["mixes"] = [
            {"fromName": a, "toName": c, "duration": time}
            for a, c, time in zip(
                settings.get("fromAnimation", []),
                settings.get("toAnimation", []),
                settings.get("duration", []),
            )
        ]
        return skeleton_id

    def visit(ref, muted=False):
        track = b.deref(playable, ref)
        tr = read_tree(track)
        muted = muted or tr.get("m_Muted", False)
        if muted:
            return
        clips = tr.get("m_Clips", [])
        all_ends.extend(c["m_Start"] + c["m_Duration"] for c in clips)
        target = b.deref(director, track_bindings.get(track.path_id))
        target_go = target if target and target.type.name == "GameObject" else (
            b.field(target, "m_GameObject") if target else None
        )
        node = indices.get(target_go.path_id) if target_go else None
        name = tr.get("m_Name", "")
        if "trackIndex" in tr and clips:
            if node not in graphic_by_node:
                raise ValueError(f"{ident}: missing Spine track binding {name}")
            graphic = graphic_by_node[node]
            skeleton_id = register_skeleton(node, graphic)
            _, _, _, skel_bytes, skel_json = asset_refs[skeleton_id]
            animations = []
            for clip in clips:
                item = b.deref(track, clip["m_Asset"])
                tpl = read_tree(item)["template"]
                reference = b.deref(item, tpl.get("animationReference"))
                if not reference:
                    raise ValueError(f"{ident}: unresolved animation reference {clip['m_DisplayName']}")
                animation = read_tree(reference)["animationName"]
                if not spine_has_animation(skel_bytes, skel_json, animation):
                    warnings["missing_skeleton_animations"][f"{nodes[node]['path']}:{animation}"] += 1
                    continue
                animations.append({
                    "name": animation, **timing(clip), "loop": bool(tpl.get("loop")),
                    "settings": {key: tpl[key] for key in TRACK_SETTINGS},
                    "easeIn": clip["m_EaseInDuration"], "easeOut": clip["m_EaseOutDuration"],
                    "blendIn": clip["m_BlendInDuration"], "blendOut": clip["m_BlendOutDuration"],
                })
            if animations:
                tracks.append({"node": node, "trackIndex": tr["trackIndex"], "clips": animations})
        elif name.startswith("Activation Track") and node is not None:
            activation_by_node[node].extend(map(span, clips))
        elif "m_InfiniteClip" in tr and node is not None:
            paths = relative_paths(node)
            infinite = b.field(track, "m_InfiniteClip")
            if infinite:
                curves.extend(clip_curves(infinite, paths, {}, warnings))
            for clip in clips:
                animation = b.field(b.deref(track, clip["m_Asset"]), "m_Clip")
                if animation:
                    w = timing(clip)
                    w["end"] = w.pop("duration") + w["start"]
                    curves.extend(clip_curves(animation, paths, w, warnings))
        for child in tr.get("m_Children", []):
            visit(child, muted)
        for clip in clips:
            item = b.deref(track, clip["m_Asset"])
            body = read_tree(item)
            if "EventReference" in body:
                fmod.append({
                    "guid": body["EventReference"]["Guid"], **timing(clip),
                    "kind": "voice" if "Voice" in body["m_Name"] else "sfx",
                    "stopType": body.get("StopType"), "volume": tr.get("template", {}).get("volume", 1),
                    "fadeIn": max(0, clip["m_EaseInDuration"], clip["m_BlendInDuration"]),
                    "fadeOut": max(0, clip["m_EaseOutDuration"], clip["m_BlendOutDuration"]),
                })
            if "sourceGameObject" in body and body.get("active"):
                pointer = body["sourceGameObject"]
                controlled = b.deref(director, exposed.get(str(pointer["exposedName"]), pointer["defaultValue"]))
                index = indices.get(controlled.path_id) if controlled else None
                if index is not None:
                    activation_by_node[index].append(span(clip))

    for ref in timeline["m_Tracks"]:
        visit(ref)
    if not tracks or "" not in asset_check or not fmod or not texture_cache:
        raise ValueError(f"{ident}: scene needs primary Spine, FMOD and backgrounds")
    primary_scale = next(
        (settings.get("scale", 0.01) for key, _, settings, _, _ in asset_refs.values() if key == ""),
        0.01,
    ) or 0.01
    for meta in settings_by_node.values():
        meta["scale"] = meta["scale"] / primary_scale
    used = {t["node"] for t in tracks}
    used.update(i for i, n in enumerate(nodes) if n["texture"] or n.get("solid"))
    for i in list(used):
        while parents[i] >= 0:
            i = parents[i]
            used.add(i)
    remap = {old: new for new, old in enumerate(sorted(used))}
    selected_nodes = []
    for old, new in remap.items():
        n = nodes[old]
        n["parent"] = remap.get(n["parent"], -1)
        selected_nodes.append(n)
    for t in tracks:
        t["node"] = remap[t["node"]]
    paths = {p["path"] for p in selected_nodes}
    if len(paths) != len(selected_nodes):
        raise ValueError(f"{ident}: multiple exported nodes have the same Unity path")
    activations = [
        {"node": remap[i], "clips": c}
        for i, c in activation_by_node.items()
        if i in remap and c
    ]
    curves = [c for c in curves if c["path"] in paths]
    for item in texture_cache.values():
        image_hash = item["hash"]
        if any(n["texture"] == image_hash for n in selected_nodes):
            texture_info[image_hash] = {
                key: item[key]
                for key in ("width", "height", "bytes", "repeat")
                if key in item
            }
    duration = timeline["m_FixedDuration"] if timeline["m_DurationMode"] == 1 else max(all_ends)
    scene = {
        "revision": revision, "duration": duration, "nodes": selected_nodes,
        "tracks": tracks, "curves": curves, "activations": activations,
        "assets": settings_by_node, "textures": texture_info,
    }
    output_path = f"spine/cutscenes/timelines/{ident}.r{revision}.json"
    save_json(output / output_path, scene)
    return {
        "id": ident, "timeline": f"Char{ident}", "path": output_path, "revision": revision,
        "source": b.source(playable), "animationClips": sum(len(t["clips"]) for t in tracks),
        "curves": len(curves), "activations": len(activations),
        "spine": asset_check, "textures": list(texture_cache.values()), "events": fmod,
        "warnings": {k: dict(v) for k, v in warnings.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game_dir", type=Path)
    parser.add_argument("output", type=Path, help="staging directory for extracted files")
    parser.add_argument("timelines", nargs="+", metavar="ID:REVISION")
    parser.add_argument("--catalog", type=Path, help="current runtime catalog, if available")
    parser.add_argument(
        "--cache", type=Path, action="append", default=[],
        help="additional read-only Addressables cache root",
    )
    args = parser.parse_args()
    data = args.game_dir / "BrownDust II_Data"
    aa = data / "StreamingAssets" / "aa"
    UnityPy.config.FALLBACK_UNITY_VERSION = "2022.3.62f2"
    targets = []
    for arg in args.timelines:
        match = re.fullmatch(r"(\d{6}):([1-9]\d*)", arg)
        if not match:
            parser.error(f"Invalid target {arg}; use ID:REVISION")
        targets.append((match[1], int(match[2])))
    if len({ident for ident, _ in targets}) != len(targets):
        parser.error("Choose one revision for each costume ID")
    rows = list(
        catalog_bundles(
            args.catalog or aa / "catalog.json",
            [data / "Addressable", *args.cache],
            aa,
            [ident for ident, _ in targets],
        )
    )
    results = []
    for ident, revision in targets:
        row = export_cutscene(ident, revision, rows, args.output)
        results.append(row)
        print(json.dumps({k: row[k] for k in ("id", "animationClips", "curves", "activations", "warnings")}))
    save_json(args.output / "cutscene-export.json", results)


if __name__ == "__main__":
    main()
