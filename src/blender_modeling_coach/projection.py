"""Image preparation. NumPy is provided by Blender. No scene or filesystem access."""


def thumbnail(pixels, width, height, limit=576):
    """Scale and flatten a Blender linear-RGBA image over paper, excluding paths and metadata."""
    import numpy as np

    if width <= 0 or height <= 0 or limit < 1:
        raise ValueError("Empty image")
    rgba = np.asarray(pixels, dtype=np.float32).reshape(height, width, 4)
    ratio = min(1, limit / max(width, height))
    w, h = max(1, round(width * ratio)), max(1, round(height * ratio))
    x = ((np.arange(w) + 0.5) * width / w).astype(int)
    y = ((np.arange(h) + 0.5) * height / h).astype(int)
    # Blender's first row is the bottom of the image.
    src = np.clip(np.nan_to_num(rgba[::-1][y[:, None], x]), 0, 1)
    rgb = src[:, :, :3] * src[:, :, 3:] + (1 - src[:, :, 3:])
    srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
    return png(np.rint(srgb * 255).astype(np.uint8))


def project(points, triangles, size=384, highlight=()):
    """Three orthographic depth-buffered clay views of only the supplied mesh, encoded as PNG."""

    import numpy as np

    vertices = np.asarray(points, dtype=float)
    faces = np.asarray(triangles, dtype=int)
    tiles = []
    for front, up in [((0, -1, 0), (0, 0, 1)), ((1, 0, 0), (0, 0, 1)), ((0.7, -1, 0.56), (0, 0, 1))]:
        forward = np.asarray(front) / np.linalg.norm(front)
        right = np.cross(up, forward)
        right /= np.linalg.norm(right)
        xyz = vertices @ np.stack((right, np.cross(right, forward), forward)).T
        # Screen Y increases downwards.
        scale = (size * 0.86) / max(1e-12, np.ptp(xyz[:, :2], axis=0).max())
        xyz = (xyz - (xyz.max(0) + xyz.min(0)) / 2) * scale
        xyz[:, :2] += size / 2
        pixels = np.full((size, size, 3), [239, 242, 247], dtype=np.uint8)
        depth = np.full((size, size), -np.inf)
        tris = xyz[faces]
        a, b, c = tris.transpose(1, 0, 2)
        normals = np.cross(b - a, c - a)
        normals /= np.maximum(1e-12, np.linalg.norm(normals, axis=1)[:, None])
        normals[normals[:, 2] < 0] *= -1
        shade = np.clip(0.53 + normals @ [-0.23, -0.32, 0.20], 0.14, 1)
        colors = (shade[:, None] * [175, 201, 226]).astype(np.uint8)
        if highlight:
            selected = np.isin(faces, highlight).all(axis=1)
            colors[selected] = (240, 92, 53)
        low = np.ceil(tris.min(axis=1)[:, :2]).astype(int)
        high = np.floor(tris.max(axis=1)[:, :2]).astype(int)
        for i in np.flatnonzero((low <= high).all(axis=1)):
            x0, y0 = low[i]
            x1, y1 = high[i] + 1
            p, q, r = tris[i]
            u, v = q - p, r - p
            det = u[0] * v[1] - u[1] * v[0]
            if abs(det) < 1e-9:
                continue
            dx = np.arange(x0, x1) - p[0]
            dy = np.arange(y0, y1)[:, None] - p[1]
            s = (dx * v[1] - dy * v[0]) / det
            t = (dy * u[0] - dx * u[1]) / det
            z = p[2] + s * u[2] + t * v[2]
            old = depth[y0:y1, x0:x1]
            mask = (s >= -1e-7) & (t >= -1e-7) & (s + t <= 1.0000001) & (z > old)
            old[mask] = z[mask]
            pixels[y0:y1, x0:x1][mask] = colors[i]
        if highlight:
            # A ring or a single selected point may not enclose any triangles.
            # Mark visible samples without drawing the back through the front.
            selected_xyz = xyz[list(highlight)]
            px, py = np.rint(selected_xyz[:, :2]).astype(int).T
            visible = selected_xyz[:, 2] >= depth[py, px] - max(1, size * 0.01)
            for yy, xx in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                pixels[py[visible] + yy, px[visible] + xx] = (240, 92, 53)
        if not tiles:
            for axis in (0, 1):
                for k in (1, 2):
                    pos = round(xyz[:, axis].min() + k * np.ptp(xyz[:, axis]) / 3)
                    if np.ptp(xyz[:, axis]) > 1:
                        if axis == 0:
                            pixels[::2, pos] = (221, 118, 73)
                        else:
                            pixels[pos, ::2] = (221, 118, 73)
        pixels[:, 0] = (200, 205, 212)
        tiles.append(pixels)
    image = np.concatenate(tiles, axis=1)

    return png(image)


def png(image):
    import struct
    import zlib

    height, width, _ = image.shape

    def chunk(name, body):
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))

    header = struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0)
    rows = b"".join(b"\0" + row.tobytes() for row in image)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )
