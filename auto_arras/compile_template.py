import typer
import json
from pathlib import Path
from math import pi, sin, cos
import os
from .config import TANK_FOV, WALLS_COLOR_COUNT, WALLS_TYPE_COUNT, JOINTS_TYPE_COUNT, POLYGON_SIZE_COUNT, POLYGON_TIER_COUNT, POLYGON_TYPE_COUNT, POLYGON_SIZE_MOVE_OFFSET, POLYGON_TIER_MOVE_OFFSET, POLYGON_TYPE_MOVE_OFFSET


app = typer.Typer()

cur_joint = 0
cur_polygon = [0, 0, 0]
cur_pos = [0, 0]
cur_type = 0
wall_size = 60
type_ch_len = 60
anchor = [-1, -1]

@app.command()
def compile(template: Path, save_path: Path | None = None, wwall_size: float = 60, aanchor: tuple[int, int] = (-1, -1)):
    "Compiles from txt template for auto_arras to json schematic for arras_paste"
    global wall_size, anchor
    wall_size = wwall_size
    #print(f'{template=}')
    anchor = aanchor
    try:
        with open(template, 'r') as f:
            c = f.read()
            compiled = compile_template(c)
            if save_path is None:
                save_path = os.path.splitext(template)[0] + '_4script.json'
    except OSError:
        compiled = compile_template(template)
    except FileNotFoundError:
        compiled = compile_template(template)
    with open(save_path, "w") as f:
        if save_path is None:
            save_path = 'template4script.json'
        json.dump(compiled, f, indent=4)
    print("Done.")
    

def compile_template(template):
    res = []
    if '\n' in template:
        template = template.split('\n')
    #print(f'{template=}')
    for line in template:
        #print(f'{line=}')
        micro = get_micro_instructions(line)
        if micro is not None and micro != 'None' and len(micro) > 0:
            res.extend(micro)
    return res




# useful commands
def press(keyCode):
    return {'action': 'press', 'keyCode': keyCode}

def release(keyCode):
    return {'action': 'release', 'keyCode': keyCode}

def noop():
    return {'action': 'noop'}

def tap(keyCode, long=False):
    if long:
        return [
        press(keyCode),
        noop(),
        release(keyCode)
    ]
    return [
        press(keyCode),
        release(keyCode)
    ]

def move(x, y, w: int | bool = False, o: tuple[int, int] = (0, 0)):
    if isinstance(w, bool):
        if w:
            w = wall_size
        else:
            w = 1
    x, y = wall_pos_to_px((x, y), w, o)
    cur_pos[0] = x
    cur_pos[1] = y
    return {'action': 'move_mouse', 'x': x, 'y': y}

def tm(wtype):
    x, y = type_to_position(
        wtype, WALLS_TYPE_COUNT, cur_pos
    )
    return move(x, y)

def cm(wtype):
    x, y = type_to_position(
        wtype, WALLS_COLOR_COUNT, cur_pos
    )
    return move(x, y)

def gwd(l, index, default='None'):
    return l[index] if index < len(l) else default

def _instant1():
    try:
        cmd["flags"].append("instant")
    except KeyError:
        cmd["flags"] = ["instant"]
    return cmd
def instant(cmd):

    if isinstance(cmd, dict):
        return _instant1(cmd)
    if isinstance(cmd, list):
        rs = []
        for i in cmd:
            rs.append(_instant1(i))
        return rs


def get_micro_instructions(instruction) -> list[str]:
    global cur_joint, cur_type  
    com = instruction
    tokens = instruction.split()
    command = tokens[0]

    link = True
    i = tokens[1:]
    arg_len = len(i)
    print(f'{command=} {i=}')
    match command:
        case 'wall':
            instruction = f'tcwall place 1 x1 {i[0]} y1 {i[1]} x2 {gwd(i, 2)} y2 {gwd(i, 3)}'
        case 'type_wall':
            t = 'None'
            if len(i) % 2 == 1:
                t = i.pop(-1)
            instruction = f'tcwall place 1 x1 {i[0]} y1 {i[1]} x2 {gwd(i, 2)} y2 {gwd(i, 3)} type {t}'
        case 'color_wall':
            c = 'None'
            if len(i) % 2 == 1:
                c = i.pop(-1)
            else:
                c = -1
            instruction = f'tcwall place 1 x1 {i[0]} y1 {i[1]} x2 {gwd(i, 2)} y2 {gwd(i, 3)} color {c}'
        case 't':
            return tap(i[0])
        case 'polygon':
            klass = gwd(i, 2)
            if i != 'None':
                klass = (POLYGON_TYPE_COUNT - int(klass)) % POLYGON_TYPE_COUNT
            instruction = f'ppolygon place 1 x {i[0]} y {i[1]} class {klass} size {gwd(i, 3)} tier {gwd(i, 4)}'
        case 'polygon_type':
            klass = gwd(i, 2)
            if i != 'None':
                klass = (POLYGON_TYPE_COUNT - int(klass)) % POLYGON_TYPE_COUNT
            instruction = f'ppolygon place 0 x {i[0]} y {i[1]} class {klass} size {gwd(i, 3)} tier {gwd(i, 4)}'
        case 'joint':
            instruction = f'jjoint x1 {i[0]} y1 {i[1]} x2 {i[2]} y2 {i[3]} joint {gwd(i, 4)}'
        case _:
            link = False
    if link:
        return get_micro_instructions(instruction)
    

    btr_tkns = dict(zip(i[::2], i[1::2]))
    res = []
    print(f'{command=} {btr_tkns=}')
    match command:
        case 'tcwall':
            x1, y1 = btr_tkns.get('x1', 'None'), btr_tkns.get('y1', 'None')
            x2, y2 = btr_tkns.get('x2', 'None'), btr_tkns.get('y2', 'None')
            if x1 == x2 and y1 == y2:
                x2 = y2 = 'None'
            if x1 != 'None' and y1 != 'None':
                x1, y1 = int(x1), int(y1)
                res.append(move(x1, y1, w=True))
            place = btr_tkns.get('place')
            if place == '1':
                res.append(press('KeyX'))
                if (x2 == 'None' and y2 == 'None'):
                    res.append(release('KeyX'))
            wtype = btr_tkns.get('type', 'None')
            if wtype != 'None':
                wtype = int(wtype)
                if wtype != cur_type:
                    cur_type = wtype
                    res.extend(
                        [
                            press('KeyZ'),
                            tm(wtype),
                            release('KeyZ'),
                        ]
                    )
            color = btr_tkns.get('color', 'None')
            if color != 'None':
                color = int(color)
                if color == -1:
                    print("tapping")
                    res.extend(tap('KeyC', long=True))
                else:
                    res.extend(
                        [
                            press('KeyC'),
                            cm(color),
                            release('KeyC'),
                        ]
                    )
            else:
                print("COLOR NONE!!!!")
            if x2 != 'None' and y2 != 'None' and place == '1':
                res.append(move(x2, y2, w=True))
                res.append(release('KeyX'))
        case 'ppolygon':
            place = btr_tkns.get('place')
            x, y = btr_tkns.get('x', 'None'), btr_tkns.get('y', 'None')
            klass, size, tier = btr_tkns.get('class', 'None'), btr_tkns.get('size', 'None'), btr_tkns.get('tier', 'None')
            if x != 'None' and y != 'None':
                x, y = int(x), int(y)
                res.append(move(x, y, w=True))
            if place == '1':
                res.extend([press('KeyF'), release('KeyF')])
            if klass != 'None':
                    klass = int(klass)
            if size != 'None':
                    size = int(size)
            if tier != 'None':
                    tier = int(tier)
            print([klass, size, tier], cur_polygon)
            if [klass, size, tier] != cur_polygon:
                
                if klass != 'None':
                    res.append(instant(tap('KeyW')))
                    res.append(press('KeyZ'))
                    res.append(move(*polygon_class_move(klass), o=cur_pos))
                    res.append(release('KeyZ'))
                    cur_polygon[0] = klass
                if size != 'None':
                    if klass != 'None':
                        res.append(move(x, y, w=True))
                    res.append(instant(tap('KeyW')))
                    res.append(press('KeyZ'))
                    res.append(move(*polygon_size_move(size), o=cur_pos))
                    res.append(release('KeyZ'))
                    cur_polygon[1] = size
                if tier != 'None':
                    if size != 'None':
                        res.append(move(x, y, w=True))
                    res.append(instant(tap('KeyW')))
                    res.append(press('KeyZ'))
                    res.append(move(*polygon_tier_move(tier), o=cur_pos))
                    res.append(release('KeyZ'))
                    cur_polygon[2] = tier
            #print(f'{place=} {x=}, {y=}, {klass=} {tier=} {size=}')
        case 'jjoint':
            unit = btr_tkns.get('unit', 'None')
            x1, y1 = btr_tkns.get('x1', 'None'), btr_tkns.get('y1', 'None')
            x2, y2 = btr_tkns.get('x2', 'None'), btr_tkns.get('y2', 'None')
            joint = btr_tkns.get('joint', 'None')
            #print(f'{unit=}, {x1=}, {y1=}, {x2=}, {y2=}, {joint=}')
            if x1 != 'None' and y1 != 'None' and x2 != 'None' and y2 != 'None':
                if joint != 'None':
                    res.append(move(*anchor, w=True))
                    res.extend(select_joint(joint))
                res.append(move(x1, y1, w=True))
                res.append(press('KeyJ'))
                if unit == "grid":
                    res.append(move(x2, y2, o=(x1, y1)))
                else:
                    res.append(move(x2, y2, w=True))
                res.append(release('KeyJ'))
            else:
                print("invalid position")
        case 'drag':
            unit = btr_tkns.get('unit', 'None')
            x1, y1 = btr_tkns.get('x1', 'None'), btr_tkns.get('y1', 'None')
            x2, y2 = btr_tkns.get('x2', 'None'), btr_tkns.get('y2', 'None')
            if x1 != 'None' and y1 != 'None' and x2 != 'None' and y2 != 'None':
                res.extend([
                    move(x1, y1, w=True),
                    press('KeyD'),
                ])
                if unit == "grid":
                    res.append(move(x2, y2, o=(x1, y1)))
                else:
                    res.append(move(x2, y2, w=True))
                res.append(release('KeyD'))
            else:
                print("invalid position")
        case '_':
            print(f"Unknown instruction: {command}")
    print(f'{res=}')
    if None in res:
        print(f"None in res!")
    if len(res) > 0:
        return res

def wall_pos_to_px(
    wall_pos: tuple[int | str, int | str] | list[str],
    wall_px_size: float,
    px_offset: tuple[float, float] | list[str] = (0, 0)
) -> tuple[int, int]:

    """Converts grid position to screen position.

    If get strings, tries to convert them into number.
    """

    rx = int(float(wall_pos[0]) * float(wall_px_size) + float(px_offset[0]))
    ry = int(float(wall_pos[1]) * float(wall_px_size) + float(px_offset[1]))

    return rx, ry


def angle_to_vector(angle):
    """Converts angle to vector."""

    angle = float(angle)
    rad_angle = angle * pi / 180
    return (sin(rad_angle), -cos(rad_angle))


def type_to_position(
    type_index, type_count, offset=(0, 0)
):
    """Converts type to position."""

    type_index = int(type_index)
    type_max_angle = 360 / type_count
    type_vector = angle_to_vector(type_max_angle * (float(type_index) + 0.5))
    type_vector = wall_pos_to_px(type_vector, type_ch_len, offset)
    return type_vector


def polygon_size_move(siz, offset=(0, 0)):
    global cur_polygon
    siz = int(siz)
    size = (siz + POLYGON_SIZE_COUNT - cur_polygon[1]) % POLYGON_SIZE_COUNT
    cur_polygon[1] = siz
    w_offset = (size * POLYGON_SIZE_MOVE_OFFSET, 0)
    #print(cur_polygon, 'a', size)
    return wall_pos_to_px(w_offset, type_ch_len, offset)

def polygon_tier_move(tier, offset=(0, 0)):
    global cur_polygon
    tier = int(tier)
    size = (tier + POLYGON_TIER_COUNT - cur_polygon[2]) % POLYGON_TIER_COUNT
    cur_polygon[2] = tier
    w_offset = (size * POLYGON_TIER_MOVE_OFFSET * 0.70710678, size * POLYGON_TIER_MOVE_OFFSET * 0.70710678)
    #print(cur_polygon, 'a', size)
    return wall_pos_to_px(w_offset, type_ch_len, offset)

def polygon_class_move(typ, offset=(0, 0)):
    global cur_polygon
    typ = int(typ)
    size = (typ + POLYGON_TYPE_COUNT - cur_polygon[0]) % POLYGON_TYPE_COUNT
    cur_polygon[0] = typ
    w_offset = (size * POLYGON_TYPE_MOVE_OFFSET * 0.70710678, size * POLYGON_TYPE_MOVE_OFFSET * -0.70710678)
    #print(cur_polygon, 'a', size)
    return wall_pos_to_px(w_offset, type_ch_len, offset)

def select_joint(joint):
    global cur_joint
    joint = int(joint)
    joff = (joint + JOINTS_TYPE_COUNT - cur_joint) % JOINTS_TYPE_COUNT
    cur_joint = joint
    res = [*tap('KeyJ') * joff]
    return res