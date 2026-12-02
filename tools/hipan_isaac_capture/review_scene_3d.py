"""Build a render-only version of the exact HiPAN room geometry and overlays."""
import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdShade, Vt

from foothold_s2.nav import room_generator as rg


ROOT = "/World/HiPANReviewVisual"


def material(stage, name, color, *, emissive=False, per_face=False):
    mat = UsdShade.Material.Define(stage, f"{ROOT}/Looks/{name}")
    shader = UsdShade.Shader.Define(stage, f"{mat.GetPath()}/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(1.)
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(.72)
    pigment = shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f)
    if per_face:
        reader = UsdShade.Shader.Define(stage, f"{mat.GetPath()}/DisplayColor")
        reader.CreateIdAttr("UsdPrimvarReader_float3")
        reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("displayColor")
        reader.CreateOutput("result", Sdf.ValueTypeNames.Float3)
        pigment.ConnectToSource(reader.ConnectableAPI(), "result")
    else:
        pigment.Set(Gf.Vec3f(*color))
    if emissive:
        shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color) * .9)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    return mat


def bind(shape, mat):
    UsdShade.MaterialBindingAPI.Apply(shape.GetPrim()).Bind(mat)


def room_render_data(room):
    vertices, faces = rg.room_mesh(room)
    index = np.indices(room.cell.shape)
    tile = (index[0] // 10 + index[1] // 10) % 2
    base = np.where(tile[..., None] == 0, [.55, .57, .54], [.48, .50, .47])
    base[room.cell == rg.CELL_ROUGH] = [.35, .41, .41]
    base[room.cell == rg.CELL_STAIRS] = [.56, .35, .18]
    base[room.cell == rg.CELL_FOOTHOLD] = [.42, .44, .29]
    base[room.cell == rg.CELL_PIT] = [.18, .20, .23]
    floor_colors = base[~room.no_floor]
    box_colors = []
    wall_bounds = {(p["x0"], p["x1"], p["y0"], p["y1"]) for p in room.spec["primitives"] if p["type"] == "wall"}
    for i, box in enumerate(room.boxes):
        if i >= len(room.boxes) - 4 or box[:4] in wall_bounds:
            box_colors.append([.135, .26, .32])
        elif box[5] < 0.:
            box_colors.append([.17, .19, .22])
        else:
            box_colors.append([.74, .35, .105])
    colors = np.concatenate([floor_colors, floor_colors, np.repeat(box_colors, 12, axis=0)]).astype(np.float32)
    assert len(colors) == len(faces)
    return vertices, faces, colors


def doorway_openings(room):
    walls = [p for p in room.spec["primitives"] if p["type"] == "wall"]
    for x, y, dx, dy, has_door in room.spec.get("maze", {}).get("edges", ()):
        if not has_door:
            continue
        axis, loc, along = ("x", (x + dx) * rg.TILE_M, y * rg.TILE_M) if dx else (
                           "y", (y + dy) * rg.TILE_M, x * rg.TILE_M)
        other = "y" if dx else "x"
        pieces = [(p[f"{other}0"], p[f"{other}1"]) for p in walls
                  if p[f"{axis}0"] < loc < p[f"{axis}1"] and
                  p[f"{axis}1"] - p[f"{axis}0"] < .4 and
                  p[f"{other}0"] >= along - 1e-5 and p[f"{other}1"] <= along + rg.TILE_M + 1e-5]
        for left, right in zip(sorted(pieces), sorted(pieces)[1:]):
            if .60 <= right[0] - left[1] <= 1.35:
                yield axis, loc, left[1], right[0]


def box(stage, path, xyz, scale, texture):
    geom = UsdGeom.Cube.Define(stage, path)
    geom.CreateSizeAttr(1.)
    mesh = UsdGeom.XformCommonAPI(geom)
    mesh.SetTranslate(Gf.Vec3d(*xyz))
    mesh.SetScale(Gf.Vec3f(*scale))
    bind(geom, texture)


def light(stage, name, azimuth, altitude, power, tint):
    import math

    az, el = math.radians(azimuth), math.radians(altitude)
    direction = Gf.Vec3d(math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))
    source = UsdLux.DistantLight.Define(stage, f"{ROOT}/{name}")
    source.CreateIntensityAttr(power)
    source.CreateAngleAttr(12.)
    source.CreateColorAttr(Gf.Vec3f(*tint))
    world = Gf.Matrix4d().SetLookAt(direction, Gf.Vec3d(0), Gf.Vec3d(0, 0, 1)).GetInverse()
    UsdGeom.Xformable(source).AddTransformOp().Set(world)


def force_native_opacity(stage, env_names, ids):
    # Preserve the asset's surface bindings and color channels. Only existing
    # opacity inputs on authorable Go2 material shaders are changed.
    modified = []
    for index in ids:
        root = stage.GetPrimAtPath(env_names[index])
        for prim in Usd.PrimRange(root):
            if not prim.IsA(UsdShade.Shader):
                continue
            for attr in prim.GetAttributes():
                name = attr.GetName().lower()
                if not name.startswith("inputs:"):
                    continue
                if name in ("inputs:enable_opacity", "inputs:enable_transmission"):
                    attr.Set(False)
                elif name in ("inputs:opacity", "inputs:opacity_constant", "inputs:transmission_weight"):
                    attr.ClearConnections()
                    attr.Set(0. if "transmission" in name else 1.)
                else:
                    continue
                modified.append(str(attr.GetPath()))
    return modified


class ReviewScene:
    def __init__(self, stage, raw, records, rooms, benchmark):
        self.stage, self.rooms = stage, rooms
        surface = material(stage, "Room", None, per_face=True)
        path_color = material(stage, "Path", (.94, .57, .04), emissive=True)
        goal_color = material(stage, "Goal", (.025, .78, .36), emissive=True)
        doorway_color = material(stage, "DoorJamb", (.21, .53, .68), emissive=True)
        light(stage, "Sun", 47, 58, 1250., (1.0, .94, .86))
        light(stage, "Fill", 213, 47, 540., (.84, .92, 1.0))
        for name in raw.scene.terrain.terrain_prim_paths:
            original = stage.GetPrimAtPath(name)
            if not original.IsValid():
                raise ValueError(f"Missing evaluated terrain renderer: {name}")
            UsdGeom.Imageable(original).MakeInvisible()

        self.offsets = {}
        self.robot = {}
        self.guides = {}
        self.active = None
        authored_shapes = []
        doors = 0
        for record in records:
            key, i = record["key"], record["index"]
            kind = key[0]
            room = rooms[kind]
            goal_xy = np.asarray(benchmark.episodes[key]["goal_xy"])
            if kind not in self.offsets:
                sample_xy = np.asarray(benchmark.episodes[key]["start_xy"])
                foot = float(self.floor(room, sample_xy))
                offset = np.array([*-record["world_to_room"], record["room_floor_offset"] - foot])
                self.offsets[kind] = offset
                v, f, color = room_render_data(room)
                prim_path = f"{ROOT}/Room_{kind}"
                mesh = UsdGeom.Mesh.Define(stage, prim_path)
                mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy((v + offset).astype(np.float32)))
                mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(f), 3, dtype=np.int32)))
                mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(f.ravel()))
                mesh.CreateDoubleSidedAttr(True)
                mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
                UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("displayColor", Sdf.ValueTypeNames.Color3fArray,
                    UsdGeom.Tokens.uniform).Set(Vt.Vec3fArray.FromNumpy(color))
                bind(mesh, surface)
                authored_shapes.append((kind, len(f), sum(1 for p in room.spec["primitives"] if p["type"] == "wall")))
                for axis, loc, a, b in doorway_openings(room):
                    doors += 1
                    for end, mark in enumerate((a, b)):
                        xy = (loc, mark) if axis == "x" else (mark, loc)
                        scale = (.24, .024, 1.18) if axis == "x" else (.024, .24, 1.18)
                        box(stage, f"{prim_path}/Door{doors}_{end}", np.array([*xy, .59]) + offset,
                            scale, doorway_color)
            offset = self.offsets[kind]
            guides = UsdGeom.Xform.Define(stage, f"{ROOT}/Task_{i}")
            self.robot[i] = UsdGeom.Imageable(stage.GetPrimAtPath(raw.scene.env_prim_paths[i]))
            self.guides[i] = UsdGeom.Imageable(guides)
            marker = UsdGeom.Cylinder.Define(stage, f"{guides.GetPath()}/Goal")
            marker.CreateRadiusAttr(.075)
            marker.CreateHeightAttr(1.22)
            marker.CreateAxisAttr(UsdGeom.Tokens.z)
            z = float(self.floor(room, goal_xy))
            UsdGeom.XformCommonAPI(marker).SetTranslate(Gf.Vec3d(*(np.array([*goal_xy, z + .61]) + offset)))
            bind(marker, goal_color)
            box(stage, f"{guides.GetPath()}/GoalFlag", np.array([*goal_xy, z+1.21]) + offset,
                (.30, .26, .06), goal_color)
            trail = UsdGeom.BasisCurves.Define(stage, f"{guides.GetPath()}/Trail")
            trail.CreateTypeAttr(UsdGeom.Tokens.linear)
            trail.CreateWidthsAttr(Vt.FloatArray([.042]))
            trail.SetWidthsInterpolation(UsdGeom.Tokens.constant)
            bind(trail, path_color)
            record["trail"] = trail
            print(f"REVIEW_GOAL {kind}/{key[1]} xyz={np.round(np.array([*goal_xy,z])+offset,3).tolist()}", flush=True)
        opacity_inputs = force_native_opacity(stage, raw.scene.env_prim_paths, self.robot)
        print(f"REVIEW_GEOMETRY rooms={authored_shapes} marked_doorways={doors} native_opacity_inputs={len(opacity_inputs)}", flush=True)
        self.activate(set())

    @staticmethod
    def floor(room, xy):
        ij = np.floor(np.asarray(xy) / rg.RES).astype(int).clip(0, rg.N-1)
        return room.height[ij[..., 0], ij[..., 1]]

    def activate(self, ids):
        if ids == self.active:
            return
        for i, prim in self.robot.items():
            for vis in (prim, self.guides[i]):
                if i in ids:
                    vis.MakeVisible()
                else:
                    vis.MakeInvisible()
        self.active = ids.copy()

    def trail(self, record):
        path = np.asarray(record["path"], dtype=float)[::2, :2]
        if len(path) < 2:
            return
        kind = record["key"][0]
        z = self.floor(self.rooms[kind], path) + .024
        xyz = np.column_stack([path, z]) + self.offsets[kind]
        wire = record["trail"]
        wire.CreatePointsAttr().Set(Vt.Vec3fArray.FromNumpy(xyz.astype(np.float32)))
        wire.CreateCurveVertexCountsAttr().Set(Vt.IntArray([len(path)]))
