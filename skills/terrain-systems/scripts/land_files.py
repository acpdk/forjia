"""Writes a land as pictures and GLB. Imported by shape_land.py, never run."""

from __future__ import annotations

import itertools
import json
import struct
import zlib

import numpy as np

FLOAT, UINT, UBYTE = 5126, 5125, 5121


def png(values) -> bytes:
    """A PNG of a grid: 16-bit grey for uint16, 8-bit RGB for uint8 with three channels."""
    deep = values.dtype == np.uint16
    rows, columns = values.shape[:2]
    raw = (values.astype(">u2").view(np.uint8) if deep else values).reshape(rows, -1)
    pixel = 2 if deep else 3
    change = raw.copy()
    change[:, pixel:] -= raw[:, :-pixel]   # each pixel against the one on its left
    lines = np.hstack([np.ones((rows, 1), np.uint8), change]).tobytes()

    def chunk(kind: bytes, body: bytes) -> bytes:
        named = kind + body
        return struct.pack(">I", len(body)) + named + struct.pack(">I", zlib.crc32(named))

    head = struct.pack(">IIBBBBB", columns, rows, 16 if deep else 8, 0 if deep else 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(lines, 6))
            + chunk(b"IEND", b""))


def sample(values, rows, columns):
    """The grid between its cells; `rows` and `columns` are places in cells."""
    last = len(values) - 1
    rows, columns = np.clip(rows, 0, last), np.clip(columns, 0, last)
    row = np.minimum(rows.astype(np.int64), last - 1)
    column = np.minimum(columns.astype(np.int64), last - 1)
    v, u = rows - row, columns - column
    if values.ndim == 3:
        v, u = v[..., None], u[..., None]
    return ((values[row, column] * (1 - u) + values[row, column + 1] * u) * (1 - v)
            + (values[row + 1, column] * (1 - u) + values[row + 1, column + 1] * u) * v)


def surface(height, colour, size: float, squares: int, tiles: int):
    """The land cut in tiles x tiles meshes, each with its middle at its own origin."""
    count = len(height)
    line = np.linspace(0, count, squares + 1) - 0.5
    rows, columns = np.meshgrid(line, line, indexing="ij")
    tall = sample(height, rows, columns)
    step = size / squares
    down, right = np.gradient(tall, step)
    normal = np.stack([-right, np.ones_like(tall), -down], 2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    flat = (line + 0.5) / count
    point = np.stack([np.tile(flat * size - size / 2, (squares + 1, 1)), tall,
                      np.tile(flat[:, None] * size - size / 2, (1, squares + 1))], 2)
    place = np.stack([(columns + 0.5) / count, (rows + 0.5) / count], 2)
    paint = np.clip(sample(colour, rows, columns) * 255 + 0.5, 0, 255).astype(np.uint8)
    paint = np.dstack([paint, np.full(tall.shape, 255, np.uint8)])
    cuts = np.linspace(0, squares, tiles + 1).astype(int)
    for top, bottom in itertools.pairwise(cuts):
        for left, end in itertools.pairwise(cuts):
            part = (slice(top, bottom + 1), slice(left, end + 1))
            points = point[part].reshape(-1, 3)
            low, high = points.min(0), points.max(0)
            middle = (low + high) / 2
            high_count, wide = bottom - top, end - left + 1
            first = (np.arange(high_count)[:, None] * wide + np.arange(wide - 1)).ravel()
            faces = np.stack([first, first + wide, first + 1, first + 1, first + wide,
                              first + wide + 1], 1)
            yield ({"place": middle.round(3).tolist(), "size_m": (high - low).round(3).tolist(),
                    "triangles": 2 * len(first)},
                   (points - middle, normal[part].reshape(-1, 3), place[part].reshape(-1, 2),
                    paint[part].reshape(-1, 4), faces.ravel()))


def glb(name: str, mesh) -> bytes:
    points, normals, places, colours, faces = mesh
    blob, views, entries = bytearray(), [], []
    for values, kind, component in ((points.astype("<f4"), "VEC3", FLOAT),
                                    (normals.astype("<f4"), "VEC3", FLOAT),
                                    (places.astype("<f4"), "VEC2", FLOAT),
                                    (colours, "VEC4", UBYTE),
                                    (faces.astype("<u4"), "SCALAR", UINT)):
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": values.nbytes})
        entries.append({"bufferView": len(views) - 1, "componentType": component,
                        "count": len(values), "type": kind})
        blob += values.tobytes()
    entries[0] |= {"min": points.astype("<f4").min(0).tolist(),
                   "max": points.astype("<f4").max(0).tolist()}
    entries[3]["normalized"] = True
    scene = {"asset": {"version": "2.0", "generator": "ForjIA shape_land.py"}, "scene": 0,
             "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
             "meshes": [{"name": name, "primitives": [{
                 "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3},
                 "indices": 4, "material": 0}]}],
             "materials": [{"name": "land", "pbrMetallicRoughness": {
                 "metallicFactor": 0.0, "roughnessFactor": 0.95}}],
             "accessors": entries, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    text = json.dumps(scene, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    return (struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob))
            + struct.pack("<II", len(text), 0x4E4F534A) + text
            + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
