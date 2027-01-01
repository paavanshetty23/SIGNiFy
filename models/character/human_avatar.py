"""Stylized anime/Genshin-inspired female avatar, authored for the existing signing rig.

All meshes and materials are procedural; no external avatar assets are needed.
Coordinates and named bones match rig_definition.py. Continuous arm/sleeve
skinning eliminates robotic ball-joint gaps, and layered hair/expressive eyes
preserve clear non-manual facial markers for ISL signing.
"""
import math


def build_human_body(skin, clothing, armature):
    import bpy
    import bmesh
    from mathutils import Matrix, Vector

    def material(name, color, roughness=.55, specular=.18):
        result = bpy.data.materials.new(name)
        result.diffuse_color = (*color, 1)
        result.use_nodes = True
        shader = result.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = (*color, 1)
        shader.inputs['Roughness'].default_value = roughness
        spec = shader.inputs.get('Specular IOR Level')
        if spec is not None:
            spec.default_value = specular
        return result

    # Clean stylized anime skin & clothing shading (remove noisy procedural bump).
    for mat, base_color, rough, spec in [
        (skin, (.86, .62, .48, 1.0), .62, .12),
        (clothing, (.07, .22, .36, 1.0), .72, .10),
    ]:
        if mat and mat.use_nodes:
            bsdf = mat.node_tree.nodes.get('Principled BSDF')
            if bsdf:
                bsdf.inputs['Base Color'].default_value = base_color
                bsdf.inputs['Roughness'].default_value = rough
                s = bsdf.inputs.get('Specular IOR Level')
                if s is not None:
                    s.default_value = spec
            # Disconnect noisy bump if present so anime skin/cloth stays clean.
            for link in list(mat.node_tree.links):
                if link.to_socket.name in {'Normal', 'Roughness'}:
                    mat.node_tree.links.remove(link)

    materials = [
        skin,                                                   # 0: Skin
        clothing,                                               # 1: Navy-teal bodice
        material('AvatarHair', (.085, .052, .068), .52, .24),   # 2: Rich dark plum-chestnut hair
        material('AvatarEyes', (.96, .96, .97), .14, .35),      # 3: Clean sclera
        material('AvatarIris', (.13, .42, .66), .18, .30),      # 4: Stylized sapphire-teal iris
        material('AvatarPupil', (.02, .03, .06), .12, .25),     # 5: Deep pupil / upper iris ring
        material('AvatarLips', (.76, .42, .42), .42, .15),      # 6: Soft rose lip
        material('AvatarMouthLine', (.28, .12, .11), .65, .05), # 7: Clean lash / mouth line
        material('AvatarBlush', (.86, .52, .48), .75, .05),     # 8: Subtle warm cheek/ear tint
        material('AvatarCollar', (.93, .92, .88), .68, .08),    # 9: Crisp cream collar/cuffs
        material('AvatarGoldTrim', (.85, .68, .28), .30, .45),  # 10: Gold trim & brooch
    ]

    mesh = bpy.data.meshes.new('SignerBody')
    obj = bpy.data.objects.new('SignerBody', mesh)
    bpy.context.collection.objects.link(obj)
    for mat in materials:
        mesh.materials.append(mat)

    bm = bmesh.new()
    weights = bm.verts.layers.deform.new()
    groups = {}

    def get_group(bone):
        if bone not in groups:
            groups[bone] = obj.vertex_groups.new(name=bone).index
        return groups[bone]

    def finish(vertices, faces, mat, bone):
        gid = get_group(bone)
        for vertex in vertices:
            vertex[weights][gid] = 1.0
        for face in faces:
            face.material_index = mat

    def ellipsoid(center, scale, mat=0, bone='Head', segments=24, rotation=None):
        before = set(bm.faces)
        transform = Matrix.Translation(center)
        if rotation is not None:
            transform @= rotation
        transform @= Matrix.Diagonal((*scale, 1))
        result = bmesh.ops.create_uvsphere(
            bm, u_segments=segments, v_segments=14, radius=1, matrix=transform
        )
        finish(result['verts'], set(bm.faces) - before, mat, bone)

    def tube(points, radii, mat, bone, segments=20, caps=True):
        """Smooth tapered tube following a polyline."""
        rings, created_faces, created_verts = [], [], []
        for index, (point, radius) in enumerate(zip(points, radii)):
            direction = Vector(points[min(index + 1, len(points) - 1)]) - Vector(points[max(0, index - 1)])
            rotation = direction.to_track_quat('Z', 'Y').to_matrix()
            ring = []
            for step in range(segments):
                angle = 2 * math.pi * step / segments
                vertex = bm.verts.new(
                    Vector(point) + rotation @ Vector((radius * math.cos(angle), radius * math.sin(angle), 0))
                )
                ring.append(vertex)
                created_verts.append(vertex)
            rings.append(ring)
        for first, second in zip(rings, rings[1:]):
            for step in range(segments):
                after = (step + 1) % segments
                created_faces.append(bm.faces.new((first[step], first[after], second[after], second[step])))
        if caps:
            created_faces.append(bm.faces.new(tuple(reversed(rings[0]))))
            created_faces.append(bm.faces.new(tuple(rings[-1])))
        finish(created_verts, created_faces, mat, bone)

    def profile(rings, mat, bone, segments=48):
        """Loft (z, half-width, front-depth, back-depth) into a smooth form."""
        rows, vertices, faces = [], [], []
        for z, width, front, back in rings:
            row = []
            for step in range(segments):
                theta = step * 2 * math.pi / segments
                sine = math.sin(theta)
                vertex = bm.verts.new((width * math.cos(theta), (front if sine >= 0 else back) * sine, z))
                row.append(vertex)
                vertices.append(vertex)
            rows.append(row)
        for first, second in zip(rows, rows[1:]):
            for step in range(segments):
                after = (step + 1) % segments
                faces.append(bm.faces.new((first[step], first[after], second[after], second[step])))
        faces.extend([bm.faces.new(tuple(reversed(rows[0]))), bm.faces.new(tuple(rows[-1]))])
        finish(vertices, faces, mat, bone)

    # ── 1. Stylized Female Torso & Fitted Tunic (No shoulder-pad bulge) ──
    profile([
        (.87, .148, .080, .070),
        (.91, .154, .084, .074),
        (.97, .138, .080, .070),
        (1.04, .122, .076, .068),
        (1.12, .128, .085, .070),
        (1.22, .148, .098, .074),
        (1.31, .165, .088, .070),
        (1.37, .178, .074, .062),
        (1.405, .155, .058, .052),
        (1.430, .105, .048, .044),
        (1.445, .052, .040, .038),
    ], 1, 'Chest')

    # Crisp cream V-collar & gold neckline trim + center brooch.
    collar = [
        (-.058, .038, 1.444),
        (-.042, .054, 1.425),
        (0.0, .076, 1.385),
        (.042, .054, 1.425),
        (.058, .038, 1.444),
    ]
    tube(collar, [.009, .011, .012, .011, .009], 9, 'Chest', 12)
    gold_trim = [(x, y + .006, z - .006) for x, y, z in collar]
    tube(gold_trim, [.003, .0035, .004, .0035, .003], 10, 'Chest', 10)
    ellipsoid((0.0, .084, 1.380), (.012, .006, .015), 10, 'Chest', segments=16)

    # Waist sash / belt with subtle gold buckle.
    profile([
        (1.02, .126, .080, .072),
        (1.045, .125, .079, .071),
        (1.07, .127, .081, .072),
    ], 9, 'Spine', segments=40)
    ellipsoid((0.0, .082, 1.045), (.016, .005, .011), 10, 'Spine', segments=14)

    # Slender neck.
    ellipsoid((0, -.005, 1.462), (.037, .036, .075), 0, 'Neck')

    # ── 2. Genshin-Style Head & Expressive Anime Face ──
    profile([
        (1.462, .018, .040, .030),
        (1.472, .034, .058, .040),
        (1.490, .056, .078, .056),
        (1.518, .078, .094, .074),
        (1.552, .092, .101, .088),
        (1.592, .096, .100, .094),
        (1.632, .094, .093, .094),
        (1.666, .082, .079, .082),
        (1.690, .056, .051, .057),
        (1.704, .012, .011, .012),
    ], 0, 'Head')

    # Soft anime ears.
    for side in [-1, 1]:
        ellipsoid((side * .097, .002, 1.568), (.015, .018, .030))
        ellipsoid((side * .103, .010, 1.568), (.007, .009, .018), 8)

    # Large expressive anime eyes with dual catchlights & winged upper lashes.
    for side in [-1, 1]:
        x = side * .039
        # Sclera
        ellipsoid((x, .091, 1.592), (.024, .014, .0175), 3)
        # Colored iris (vertical anime oval)
        ellipsoid((x, .1035, 1.592), (.0125, .0055, .0148), 4)
        # Upper iris shadow / pupil
        ellipsoid((x, .1075, 1.593), (.0068, .0030, .0085), 5)
        # Primary & secondary bright anime catchlights
        ellipsoid((x - .005, .1095, 1.600), (.0032, .0014, .0032), 3, segments=12)
        ellipsoid((x + .005, .1092, 1.586), (.0018, .0010, .0018), 3, segments=10)
        # Winged upper eyelash arch
        lid = [
            (
                x + side * (-.023 + .049 * i / 14),
                .099 + .007 * math.sin(math.pi * i / 14),
                1.593 + .016 * math.sin(math.pi * i / 14) + (.002 if i > 11 else 0),
            )
            for i in range(15)
        ]
        tube(lid, [.0022 + .0014 * math.sin(math.pi * i / 14) for i in range(15)], 7, 'Head', 10)
        # Clean expressive eyebrow above eye
        brow = [
            (
                x - .024 + .048 * i / 12,
                .096 + .003 * math.sin(math.pi * i / 12),
                1.615 + .004 * math.sin(math.pi * i / 12),
            )
            for i in range(13)
        ]
        tube(brow, [.0012 + .0010 * math.sin(math.pi * i / 12) for i in range(13)], 2, 'Head', 10)
        # Subtle soft cheek blush
        ellipsoid((side * .058, .088, 1.563), (.016, .005, .007), 8, segments=14)

    # Delicate anime nose (subtle ridge, no dark nostril spheres) & clean expressive mouth.
    nose = [(0, .101, 1.592), (0, .112, 1.572), (0, .118, 1.560), (0, .113, 1.553)]
    tube(nose, [.004, .0055, .006, .004], 0, 'Head', 12)

    mouth = [
        (-.020 + .040 * i / 14, .103 - .005 * abs(i - 7) / 7, 1.527 + .0025 * (abs(i - 7) / 7) ** 2)
        for i in range(15)
    ]
    tube(mouth, [.0011 + .0007 * math.sin(math.pi * i / 14) for i in range(15)], 7, 'Head', 10)
    lower_lip = [(x, y - .001, z - .0025) for x, y, z in mouth[3:12]]
    tube(lower_lip, [.0014 * math.sin(math.pi * i / 8) + .0008 for i in range(9)], 6, 'Head', 10)

    # ── 3. Genshin-Style Layered Hair (Crown, Swept Bangs, Side Locks, Back) ──
    vertices, faces, rows = [], [], []
    for row in range(19):
        ring = []
        for step in range(64):
            phi = 2 * math.pi * step / 64
            edge = 1.62 - .48 * max(math.sin(phi), 0) + .14 * max(-math.sin(phi), 0)
            theta = .012 + row / 18 * edge
            ripple = 1 + .012 * math.sin(10 * phi + theta * 2)
            co = (
                .108 * math.sin(theta) * math.cos(phi) * ripple,
                -.006 + .112 * math.sin(theta) * math.sin(phi) * ripple,
                1.592 + .138 * math.cos(theta) + .008 * math.sin(theta) * math.cos(phi),
            )
            vertex = bm.verts.new(co)
            vertices.append(vertex)
            ring.append(vertex)
        rows.append(ring)
    for first, second in zip(rows, rows[1:]):
        for step in range(64):
            faces.append(bm.faces.new((first[step], first[(step + 1) % 64], second[(step + 1) % 64], second[step])))
    faces.append(bm.faces.new(tuple(reversed(rows[0]))))

    hair_rows = [rows[-1]]
    for row in range(1, 13):
        t = row / 12
        ring = []
        for step, top in enumerate(rows[-1]):
            phi = 2 * math.pi * step / 64
            co = top.co.copy()
            co.x *= 1 + .20 * t
            co.x += .004 * math.cos(phi) * math.sin(3 * math.pi * t)
            co.y -= .022 * t
            co.z = co.z * (1 - t) + (1.30 + .012 * math.sin(6 * phi)) * t
            vertex = bm.verts.new(co)
            vertices.append(vertex)
            ring.append(vertex)
        hair_rows.append(ring)
    for first, second in zip(hair_rows, hair_rows[1:]):
        for step in range(64):
            if math.sin(2 * math.pi * (step + .5) / 64) < .40:
                faces.append(bm.faces.new((first[step], first[(step + 1) % 64], second[(step + 1) % 64], second[step])))
    finish(vertices, faces, 2, 'Head')

    # Swept front bangs & face-framing side locks (keeping eyebrows clearly visible).
    bang_specs = [
        ([(.01, .065, 1.715), (.032, .092, 1.675), (.052, .098, 1.645), (.068, .090, 1.622)], [.014, .016, .011, .003]),
        ([(-.01, .065, 1.715), (-.028, .095, 1.675), (-.044, .100, 1.648), (-.056, .094, 1.628)], [.014, .015, .010, .003]),
        ([(.0, .072, 1.712), (.008, .098, 1.672), (.014, .104, 1.646), (.018, .098, 1.628)], [.012, .013, .009, .0025]),
        ([(.082, .048, 1.65), (.102, .058, 1.57), (.098, .064, 1.49), (.082, .060, 1.42)], [.014, .016, .011, .003]),
        ([(-.082, .048, 1.65), (-.102, .058, 1.57), (-.098, .064, 1.49), (-.082, .060, 1.42)], [.014, .016, .011, .003]),
    ]
    for pts, rads in bang_specs:
        tube(pts, rads, 2, 'Head', 12)

    # ── 4. Continuous Stylized Arms, Sleeves & Hands (No robotic joint gaps) ──
    for side, prefix in [(1, 'L'), (-1, 'R')]:
        upper, lower, hand = prefix + '_UpperArm', prefix + '_LowerArm', prefix + '_Hand'

        # Fitted short sleeve with smooth shoulder cap (no poking skin or jagged seam)
        sleeve_pts = [(side * x, 0, 1.40) for x in [.15, .19, .23, .28, .33, .36]]
        sleeve_r = [.046, .048, .047, .044, .041, .039]
        before = set(bm.verts)
        tube(sleeve_pts, sleeve_r, 1, upper, segments=24)
        for v in set(bm.verts) - before:
            ax = abs(v.co.x)
            for k in list(v[weights].keys()):
                del v[weights][k]
            torso_w = max(0.0, min(1.0, (.22 - ax) / .07))
            v[weights][get_group(upper)] = 1.0 - torso_w
            v[weights][get_group('Chest')] = torso_w
        tube([(side * .352, 0, 1.40), (side * .366, 0, 1.40)], [.040, .040], 9, upper, segments=24)

        # Continuous skin arm starting inside the sleeve cuff (0.33) through elbow (0.52) to wrist (0.80)
        arm_xs = [.33, .40, .47, .50, .52, .54, .57, .64, .72, .77, .80]
        arm_rs = [.036, .034, .032, .031, .030, .030, .031, .029, .024, .021, .020]
        before_arm = set(bm.verts)
        tube([(side * x, 0, 1.40) for x in arm_xs], arm_rs, 0, upper, segments=22)
        for v in set(bm.verts) - before_arm:
            ax = abs(v.co.x)
            for k in list(v[weights].keys()):
                del v[weights][k]
            if ax < .47:
                v[weights][get_group(upper)] = 1.0
            elif ax <= .57:
                t = (ax - .47) / .10
                v[weights][get_group(upper)] = 1.0 - t
                v[weights][get_group(lower)] = t
            elif ax < .77:
                v[weights][get_group(lower)] = 1.0
            else:
                t = min(1.0, (ax - .77) / .04)
                v[weights][get_group(lower)] = 1.0 - t
                v[weights][get_group(hand)] = t

        # Sleek sculpted palm + thenar eminence
        ellipsoid((side * .836, 0, 1.398), (.042, .036, .016), 0, hand, segments=20)
        ellipsoid((side * .824, -.020, 1.394), (.023, .022, .018), 0, hand, segments=16)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj['avatar_style'] = 'Stylized anime female signing avatar v3'
    return obj
