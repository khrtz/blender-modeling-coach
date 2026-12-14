"""Original, editable A/B studies for Blender EEVEE."""

from math import cos, pi, sin, tau

import bpy
from mathutils import Vector

INK, PAPER, GOLD, TEAL = "21203c", "fff6df", "ffc456", "59e4da"


def color(code):
    def linear(byte):
        c = int(byte, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (*(linear(code[i : i + 2]) for i in (0, 2, 4)), 1)


class Paint:
    """Arrange nodes from left to right. Turquoise nodes are exposed in the sidebar."""

    def __init__(self, name, base):
        self.mat = bpy.data.materials.new(name)
        self.mat.diffuse_color = color(base)
        self.mat.use_nodes = True
        self.tree = self.mat.node_tree
        self.tree.nodes.clear()
        self.emit = self.node("Emission", 1, 0)
        self.connect(self.node("OutputMaterial", 2, 0).inputs[0], self.emit.outputs[0])
        self.emit.inputs[0].default_value = color(base)

    def node(self, kind, x, y, label=""):
        node = self.tree.nodes.new("ShaderNode" + kind)
        node.location = (x * 215, y * 240)
        if label:
            node.name = node.label = label
        return node

    def connect(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def value(self, name, default, x, y):
        node = self.node("Value", x, y, name)
        node.outputs[0].default_value = default
        node.use_custom_color = True
        node.color = (0.05, 0.39, 0.33)
        return node.outputs[0]

    def math(self, op, x, y, *args):
        node = self.node("Math", x, y)
        node.operation = op
        for inp, arg in zip(node.inputs, args):
            self.connect(inp, arg)
        return node.outputs[0]

    def xyz(self, x, y=0):
        sep = self.node("SeparateXYZ", x, y)
        self.connect(sep.inputs[0], self.node("TexCoord", x - 1, y).outputs["Generated"])
        return sep.outputs

    def normal(self, x, y=0, direction=(-0.78, -0.4, 0.47)):
        dot = self.node("VectorMath", x, y, "Studio direction")
        dot.operation = "DOT_PRODUCT"
        self.connect(dot.inputs[0], self.node("NewGeometry", x - 1, y).outputs["Normal"])
        dot.inputs[1].default_value = Vector(direction).normalized()
        return dot.outputs["Value"]

    def ramp(self, factor, stops, x=-0.5, y=0, interpolation="CONSTANT"):
        node = self.node("ValToRGB", x, y)
        node.color_ramp.interpolation = interpolation
        elements = node.color_ramp.elements
        for i, (position, code) in enumerate(stops):
            item = elements[i] if i < 2 else elements.new(position)
            item.position = position
            item.color = color(code)
        self.connect(node.inputs[0], factor)
        return node.outputs[0]

    def finish(self, pigment):
        self.connect(self.emit.inputs[0], pigment)
        return self.mat


def flat(code):
    return Paint("Ink · " + code, code).mat


def toon(name, palette):
    p = Paint(name, palette[1][1])
    return p.finish(p.ramp(p.normal(-2), palette))


def link(col, name, data):
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    return obj


def mesh(col, name, vertices, faces, mat, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = link(col, name, data)
    data.materials.append(mat)
    for poly in data.polygons:
        poly.use_smooth = smooth
    return obj


def rings(col, name, sections, mat, n=32, tilt=0):
    """Horizontal loops from bottom to top. End caps are outside the bending region."""
    vertices, faces = [], []
    for x, y, z, w, d in sections:
        for i in range(n):
            a = tau * i / n
            vertices.append((x + w * cos(a), y + d * sin(a), z + tilt * w * cos(a)))
    for j in range(len(sections) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(vertices) - n, len(vertices)))))
    obj = mesh(col, name, vertices, faces, mat)
    for i in (-1, -2):
        obj.data.polygons[i].use_smooth = False
    return obj


def oval(col, name, pos, radii, mat, tilt=0, n=32):
    x, y, z = pos
    w, d, h = radii
    sections = []
    for j in range(17):
        a = (j - 8) * pi / 16.1
        sections.append((x, y, z + h * sin(a), w * cos(a), d * cos(a)))
    return rings(col, name, sections, mat, n, tilt)


def stroke(col, name, points, radius, mat, cyclic=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 3
    data.resolution_u = 8
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    spline.use_cyclic_u = cyclic
    for p, xyz in zip(spline.bezier_points, points):
        p.co = xyz
        p.handle_left_type = p.handle_right_type = "AUTO"
    data.materials.append(mat)
    return link(col, name, data)


def star(col, x, y, z, r, mat):
    points = [
        (x + r * cos(i * pi / 4) * k, y, z + r * 1.35 * sin(i * pi / 4) * k)
        for i, k in enumerate([1, 0.31] * 4)
    ]
    return mesh(col, "Glint", points, [tuple(range(8))], mat, False)


def face_paint(right):
    p = Paint("Cheek · designed" if right else "Cheek · light", "ffdbb9")
    if right:
        x, _, z = p.xyz(-8)
        dz = p.math("SUBTRACT", -7, -1, z, 0.265)
        dist = p.math("ABSOLUTE", -6, -1, dz)
        bump = p.math("MAXIMUM", -4, -1, p.math("SUBTRACT", -5, -1, 0.075, dist), 0)
        bias = p.math("ADD", -3, 0, x, p.math("MULTIPLY", -3, -1.3, bump, 1.75))
        mask = p.math("LESS_THAN", -2, 0, bias, p.value("Cheek", 0.65, -3, 1))
    else:
        diffuse = p.node("BsdfDiffuse", -4, 0)
        diffuse.inputs["Color"].default_value = (1, 1, 1, 1)
        rgb = p.node("ShaderToRGB", -3, 0)
        p.connect(rgb.inputs[0], diffuse.outputs[0])
        mask = p.math("GREATER_THAN", -2, 0, rgb.outputs[0], 0.4)
    return p.finish(p.ramp(mask, [(0, "db7a77"), (0.5, "ffdbb9")]))


def face(col, right):
    line, light, gold = flat("37213d"), flat(PAPER), flat(GOLD)
    dark = toon("Midnight bob", [(0, "1f193a"), (0.28, "413467"), (0.76, "655499")])
    neck = flat("bc5960")
    oval(col, "Bob", (0, 0.18, 0.12), (0.94, 0.71, 1.02), dark)
    rings(col, "Neck", [(0, 0, -1.08, 0.31, 0.3), (0, 0, -0.4, 0.26, 0.27)], neck)
    rings(
        col, "Collar", [(0, 0, -1.16, 0.85, 0.49), (0, 0, -0.98, 0.39, 0.4), (0, 0, -0.85, 0.37, 0.36)], dark
    )
    oval(col, "Clasp", (0, -0.49, -1.05), (0.072, 0.05, 0.072), gold)
    head = rings(
        col,
        "Face · cheek loops",
        [
            (0, -0.26, -0.77, 0.05, 0.12),
            (0, -0.18, -0.7, 0.23, 0.32),
            (0, -0.10, -0.54, 0.5, 0.52),
            (0, 0, -0.33, 0.70, 0.68),
            (0, 0, -0.12, 0.76, 0.71),
            (0, 0, 0.23, 0.79, 0.74),
            (0, 0, 0.54, 0.73, 0.69),
            (0, 0, 0.8, 0.51, 0.49),
            (0, 0, 0.95, 0.18, 0.19),
        ],
        face_paint(right),
    )
    teal, blush, peach = flat("1aa5a1"), flat("c66764"), flat("ef9580")
    for s in (-1, 1):
        oval(col, "Ear", (s * 0.75, -0.06, -0.19), (0.129, 0.12, 0.21), peach)
        star(col, s * 0.8, -0.57, -0.48, 0.086, gold)
        x = s * 0.345
        oval(col, "Sclera", (x, -0.699, -0.108), (0.187, 0.04, 0.118), light, 0.12 * s)
        oval(col, "Iris", (x, -0.742, -0.088), (0.103, 0.029, 0.135), line)
        oval(col, "Iris light", (x, -0.772, -0.135), (0.079, 0.01, 0.065), teal)
        oval(col, "Catchlight", (x - 0.038, -0.79, -0.051), (0.032, 0.01, 0.03), light)
        stroke(
            col,
            "Lid",
            [
                (s * a, -0.797, b)
                for a, b in [(0.155, -0.095), (0.26, 0.008), (0.42, 0.034), (0.53, 0.008), (0.58, 0.044)]
            ],
            0.025,
            line,
        )
        stroke(
            col,
            "Brow",
            [(s * a, -0.73, b) for a, b in [(0.185, 0.145), (0.35, 0.2), (0.5, 0.155)]],
            0.018,
            line,
        )
        for i in range(3):
            a = 0.42 + i * 0.05
            stroke(col, "Blush", [(s * a, -0.72, -0.30), (s * (a + 0.026), -0.72, -0.25)], 0.008, blush)
        rings(
            col,
            "Temple",
            [
                (s * 0.61, -0.63, -0.47, 0.009, 0.008),
                (s * 0.713, -0.625, 0.08, 0.093, 0.14),
                (s * 0.63, -0.54, 0.57, 0.19, 0.20),
                (s * 0.38, -0.26, 0.94, 0.16, 0.16),
            ],
            dark,
            12,
        )
    stroke(col, "Smile", [(-0.119, -0.7, -0.477), (0, -0.7, -0.505), (0.119, -0.7, -0.465)], 0.012, line)
    stroke(col, "Nose", [(-0.023, -0.752, -0.31), (0.016, -0.752, -0.342)], 0.011, neck)
    for x, z, w in [
        (-0.48, 0.21, 0.235),
        (-0.25, 0.09, 0.22),
        (0.065, 0.18, 0.22),
        (0.28, 0.28, 0.20),
        (0.485, 0.20, 0.185),
    ]:
        rings(
            col,
            "Fringe",
            [
                (x - 0.12, -0.77, z, 0.005, 0.005),
                (x, -0.74, 0.45, w, 0.08),
                (x * 0.91, -0.58, 0.73, w * 1.19, 0.17),
                (x * 0.55, -0.34, 0.96, w, 0.14),
                (0, -0.17, 1.12, 0.06, 0.045),
            ],
            dark,
            12,
        )
    star(col, 0.59, -0.91, 0.49, 0.105, gold)
    return head


def hair(col, right):
    p = Paint("Ribbon light", "7b50ac")
    shade = p.normal(-5, 1)
    if right:
        x, _, z = p.xyz(-9, -1)
        across = p.math("MULTIPLY", -8, -2, x, pi)
        arc = p.math("MULTIPLY", -6, -2, p.math("SINE", -7, -2, across), 0.054)
        delta = p.math("SUBTRACT", -5, -1, p.math("SUBTRACT", -6, -1, z, arc), p.value("Band", 0.56, -6, 0))
        distance = p.math("ABSOLUTE", -4, -1, delta)
        mask = p.math("LESS_THAN", -3, -1, distance, p.value("Width", 0.045, -4, -2.2))
        shade = p.math("ADD", -2, 0, shade, p.math("MULTIPLY", -2, -1.4, mask, 1.12))
    mat = p.finish(
        p.ramp(shade, [(0, "312558"), (0.09, "643592"), (0.50, "ad60c3"), (0.82, "ef97cb"), (1.0, "ffe0ae")])
    )
    for i, (u, v, height, w) in enumerate(
        [
            (-0.39, 0.09, 0.88, 0.19),
            (0.48, 0.08, 0.81, 0.16),
            (0.31, -0.12, 1.03, 0.23),
            (-0.12, -0.32, 1.13, 0.29),
        ]
    ):
        sections = []
        for t, offset, r in [
            (0, -0.31, 0.018),
            (0.12, 0.02, 0.48),
            (0.32, 0.26, 0.86),
            (0.50, 0.23, 1),
            (0.72, -0.06, 0.96),
            (0.87, -0.12, 0.71),
            (1, 0.04, 0.06),
        ]:
            sections.append(
                (u + offset * (1 + u), v + 0.10 * cos(t * tau), (2 * t - 1) * height, w * r, 0.65 * w * r)
            )
        main = rings(col, "Lock " + str(i + 1), sections, mat, 12)
        sub = main.modifiers.new("Smooth flow", "SUBSURF")
        sub.levels = sub.render_levels = 2
    line = flat("ae62c2")
    stroke(
        col,
        "Flyaway",
        [(-0.35, 0, 0.87), (-0.77, 0, 0.40), (-0.57, 0, -0.23), (-0.88, 0, -0.77)],
        0.011,
        line,
    )
    star(col, -0.77, -0.2, 0.66, 0.10, flat(GOLD))
    return main


def materials(col, right):
    cloth = toon("Cloth", [(0, "282943"), (0.27, "46517c"), (0.72, "687ca1")])
    lining = toon("Binding", [(0, "812d47"), (0.36, "e65649"), (0.78, "ff9571")])
    p = Paint("Fastener", GOLD)
    light = p.normal(-4, 0, (-0.62, -0.70, 0.36))
    if right:
        spec = p.math("GREATER_THAN", -3, -1, light, p.value("Glint", 0.84, -4, -1.4))
        light = p.math("ADD", -2, 0, light, spec)
        stops = [(0, "653447"), (0.19, "b76034"), (0.38, "ffbd46"), (1.0, "fff9cc")]
    else:
        stops = [(0, "986049"), (0.27, "c18a59"), (0.72, "e4b669")]
    metal = p.finish(p.ramp(light, stops))
    rings(
        col,
        "Cape",
        [
            (0, 0, -1, 0.99, 0.57),
            (0, 0, -0.39, 0.93, 0.54),
            (0, 0, 0.13, 0.73, 0.48),
            (0, 0, 0.42, 0.43, 0.32),
        ],
        cloth,
    )
    for s in [-1, 1]:
        stroke(
            col,
            "Piping",
            [(s * 0.64, -0.46, -1), (s * 0.58, -0.48, -0.50), (s * 0.36, -0.48, 0)],
            0.023,
            lining,
        )
        rings(
            col,
            "Fold",
            [
                (s * 0.19, -0.49, -0.62, 0.045, 0.04),
                (s * 0.38, -0.45, -0.21, 0.31, 0.146),
                (s * 0.43, -0.32, 0.29, 0.39, 0.25),
                (s * 0.29, -0.14, 0.8, 0.28, 0.21),
            ],
            lining,
            16,
            0.36 * s,
        )
    oval(col, "Hood", (0, -0.04, 0.53), (0.64, 0.38, 0.43), cloth)
    oval(col, "Mount", (0, -0.67, -0.2), (0.415, 0.12, 0.415), flat(INK))
    brooch = oval(col, "Medallion", (0, -0.74, -0.2), (0.355, 0.16, 0.355), metal)
    star(col, 0, -0.925, -0.2, 0.176, flat("893744"))
    for s in [-1, 1]:
        oval(col, "Stud", (s * 0.53, -0.64, 0.32), (0.113, 0.07, 0.113), metal)
        stroke(
            col,
            "Chain",
            [(s * 0.53, -0.65, 0.32), (s * 0.48, -0.73, 0.04), (s * 0.30, -0.753, -0.10)],
            0.019,
            metal,
        )
    return brooch


def outline(col, right):
    mint = toon("Porcelain", [(0, "62b1bf"), (0.14, "a2ecdd"), (0.67, "fffbde")])
    ink, rose = flat(INK), flat("ff8879")
    body = oval(col, "Spirit", (0, 0, -0.08), (0.85, 0.61, 0.74), mint)
    forms = [body]
    for s in [-1, 1]:
        forms.append(
            rings(
                col,
                "Ear",
                [
                    (s * 0.42, 0, 0.15, 0.31, 0.26),
                    (s * 0.56, 0, 0.67, 0.18, 0.16),
                    (s * 0.68, 0, 1, 0.055, 0.05),
                ],
                mint,
                16,
            )
        )
        forms.append(oval(col, "Foot", (s * 0.40, 0, -0.77), (0.174, 0.19, 0.19), mint))
        oval(col, "Eye", (s * 0.318, -0.615, -0.045), (0.061, 0.038, 0.127), ink)
        oval(col, "Cheek", (s * 0.52, -0.595, -0.235), (0.11, 0.03, 0.047), rose)
        stroke(
            col,
            "Mouth",
            [(0, -0.634, -0.172), (s * 0.065, -0.634, -0.225), (s * 0.125, -0.634, -0.19)],
            0.016,
            ink,
        )
    star(col, 0, -0.62, 0.28, 0.093, flat("fa9634"))
    if right:
        ink.use_backface_culling = True
        for obj in forms:
            obj.data.materials.append(ink)
            mod = obj.modifiers.new("Ink", "SOLIDIFY")
            mod.thickness = -0.048
            mod.use_flip_normals = True
            mod.material_offset = 1
            mod.use_rim = False
    return body


def print_dots(col, right):
    p = Paint("Screen", "ff7764")
    shade = p.normal(-4, 1)
    if right:
        x, _, z = p.xyz(-9, -1)
        freq = p.value("Frequency", 22, -9, -2)
        phase = p.math("MULTIPLY", -8, -2, freq, tau)
        waves = [
            p.math("COSINE", -6, -i * 1.35, p.math("MULTIPLY", -7, -i * 1.35, q, phase))
            for i, q in enumerate((x, z))
        ]
        grid = p.math("ADD", -5, -0.6, *waves)
        bias = p.math("MULTIPLY", -4, -0.6, grid, 0.22)
        shade = p.math("ADD", -3, 0, shade, bias)
    mat = p.finish(
        p.ramp(
            shade,
            [(0, "612755"), (0.35, "f64a66"), (0.79, "ffc968")],
            interpolation="CONSTANT" if right else "LINEAR",
        )
    )
    planet = oval(col, "Planet", (0, 0, 0), (0.8, 0.8, 0.8), mat, n=64)
    ring = flat("ffb43f")
    for r in [1.12, 1.21]:
        stroke(
            col,
            "Orbit",
            [
                (r * cos(a), r * sin(a), r * (0.39 * cos(a) + 0.21 * sin(a)))
                for a in (i * tau / 12 for i in range(12))
            ],
            0.043 if r < 1.2 else 0.012,
            ring,
            True,
        )
    star(col, -0.8, 0, 0.7, 0.125, flat("f57970"))
    star(col, 0.83, 0, -0.63, 0.09, flat("975094"))
    return planet


MAKERS = {"face": face, "band": hair, "metal": materials, "outline": outline, "print": print_dots}


def build_study(part):
    maker = MAKERS[part]
    scene = bpy.data.scenes.new(f"{list(MAKERS).index(part) + 1:02d} · {part.title()}")
    scene["mc_study"] = part
    scene.render.engine = "BLENDER_EEVEE" if bpy.app.version >= (5, 0, 0) else "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 12
    scene.render.resolution_x, scene.render.resolution_y = 1440, 720
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("Warm paper")
    scene.world.color = (0, 0, 0)
    mesh(
        scene.collection,
        "Paper",
        [(-5, 2, -3), (5, 2, -3), (5, 2, 3), (-5, 2, 3)],
        [(0, 1, 2, 3)],
        flat("f4eee5"),
    ).hide_select = True
    camera = link(scene.collection, "Comparison", bpy.data.cameras.new("Front"))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 5.55
    camera.location = (0, -9, 0)
    camera.rotation_euler.x = pi / 2
    scene.camera = camera
    camera.hide_select = True
    if part == "face":
        key = link(scene.collection, "Key", bpy.data.lights.new("Key", "SUN"))
        key.data.energy = 3
        key.data.use_shadow = False
        key.rotation_euler = Vector((0.84, 0.45, -0.30)).to_track_quat("-Z", "Y").to_euler()
    for right in (False, True):
        col = bpy.data.collections.new("B · Edit" if right else "A · Reference")
        scene.collection.children.link(col)
        target = maker(col, right)
        for obj in col.objects:
            obj.location.x += 1.36 if right else -1.36
        target["mc_target"] = "B" if right else "A"
    layer = scene.view_layers[0]
    layer.update()
    layer.objects.active = target
    target.select_set(True, view_layer=layer)
    return scene
