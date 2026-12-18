"""ジグザグチェア STEP 0〜6 を Blender 上で自動実行するスクリプト。

使い方(起動中の Blender で):
  1. 上部のタブ「Scripting(スクリプト)」を開く
  2. 「+ New(新規)」でテキストを作り、このファイルの中身を貼り付ける
  3. Alt+P(または ▶ Run Script / スクリプトを実行)

注意: 開いているシーンのオブジェクトを全部削除します(STEP 0 の手順どおり)。
      必要なら先に Ctrl+S で保存するか、新規ファイル(Ctrl+N → General)で実行してください。
"""
import math
import bpy

W, T, H, HB, D, DB = 0.37, 0.02, 0.43, 0.74, 0.43, 0.40
YB, YT = 0.05, 0.38                      # 斜め板の下端・上端の Y(中心)


def set_object_mode():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def add_box(name, dims, loc, rot_x_deg=0.0):
    """STEP 1〜4 と同じ流れ: 立方体 → 名前 → 寸法 → 位置 → Scale適用 → (回転)"""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dims                       # size=1 の立方体なので scale = 寸法
    obj.location = loc
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # Ctrl+A > Scale
    if rot_x_deg:
        obj.rotation_euler.x = math.radians(rot_x_deg)                           # 回転は適用の後
    return obj


# ---------------- STEP 0: 準備 ----------------
set_object_mode()
us = bpy.context.scene.unit_settings
us.system, us.length_unit, us.scale_length = "METRIC", "METERS", 1.0
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.context.scene.cursor.location = (0, 0, 0)

# ---------------- STEP 1〜3: 背板・座板・基板 ----------------
add_box("Back", (W, T, HB - (H - T)), (0, T / 2, ((H - T) + HB) / 2))
add_box("Seat", (W, D - T, T), (0, (T + D) / 2, H - T / 2))
add_box("Base", (W, DB, T), (0, DB / 2, T / 2))

# ---------------- STEP 4: 斜め板 ----------------
dy, dz = YT - YB, H - T
length = math.hypot(dy, dz)
angle = -math.degrees(math.atan2(dy, dz))          # 約 -38.83°(上端が前へ傾く)
add_box("Diagonal", (W, T, length), ((0), (YB + YT) / 2, H / 2), rot_x_deg=angle)

# ---------------- STEP 5: ダボ(任意) ----------------
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.006, depth=0.004, location=(-0.14, 0.41, H))
peg = bpy.context.active_object
peg.name = "Pegs"
arr = peg.modifiers.new(name="Array", type="ARRAY")
arr.count = 8
arr.use_relative_offset = False
arr.use_constant_offset = True
arr.constant_offset_displace = (0.04, 0, 0)
select_only(peg)
bpy.ops.object.modifier_apply(modifier=arr.name)   # Ctrl+A > Apply

# ---------------- STEP 6: 仕上げ ----------------
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = bpy.data.objects["Back"]
bpy.ops.object.join()                              # Ctrl+J
chair = bpy.context.active_object
chair.name = "ZigZagChair"
chair.data.name = "ZigZagChair"

bpy.context.scene.cursor.location = (0, 0, 0)      # Shift+C
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")    # Origin to 3D Cursor
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)         # All Transforms

bpy.ops.object.mode_set(mode="EDIT")               # Tab
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.0001)      # M > By Distance
bpy.ops.mesh.normals_make_consistent(inside=False) # Shift+N
bpy.ops.object.mode_set(mode="OBJECT")

for area in bpy.context.screen.areas:              # Overlays > Face Orientation(確認用)
    if area.type == "VIEW_3D":
        try:
            area.spaces.active.overlay.show_face_orientation = True
        except Exception:
            pass

print("OK: ZigZagChair を作成しました  dims =", tuple(round(v, 4) for v in chair.dimensions),
      " tris =", sum(len(p.vertices) - 2 for p in chair.data.polygons))
