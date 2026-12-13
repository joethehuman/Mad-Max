"""Compare the linked gameplay graphics to editable 1x masters, in CGB RGB555."""

from collections import Counter
from pathlib import Path
import re
import sys

import numpy as np
from export_ase import frames
from gameplay_inks import swatches, ride_slots, ride_swatches
from palette import ROOT
from pack_journey import SOURCES
from piggy_cameo import BOUND_WORLD, load

sys.path.insert(0, str(ROOT / "art"))
import maze_map
from storm_courses import geometry, boundaries, OVERLAP, SKY_PAGES

GEN = ROOT / "build/gen"
rom = b""


def open_rom(path):
    global rom
    rom = Path(path).read_bytes()


counts = Counter()


def words(rgb):
    a = np.asarray(rgb, dtype=np.uint16) >> 3
    return a[..., 0] + (a[..., 1] << 5) + (a[..., 2] << 10)


def master(path):
    return [im for im, _ in frames(ROOT / "art" / (path + ".aseprite"))]


def unit(name, bank=None):
    source = (GEN / name).read_text()
    if bank is None:
        bank = int(re.search(r"#pragma bank (\d+)", source)[1])
    data = rom[bank * 16384 : (bank + 1) * 16384]
    result = {}
    for bits, key, values in re.findall(
        r"const uint(8|16)_t (\w+)\[\d*\]\s*=\s*\{([\d,\s]+)\}", source
    ):
        dtype = "u1" if bits == "8" else "<u2"
        expected = np.fromstring(values.strip().strip(","), sep=",", dtype=dtype)
        offset = data.find(expected.tobytes())
        if offset < 0:
            raise ValueError(f"{name} {key} data missing from linked bank {bank}")
        result[key] = np.frombuffer(data, dtype, count=expected.size, offset=offset)
    return result


def indices(data):
    two = np.unpackbits(data.reshape(-1, 8, 2, 1), axis=3)
    return two[:, :, 0] + 2 * two[:, :, 1]


def raster(data, ids, attrs, pal, cols):
    pixels = indices(data)[ids].copy()
    horizontal = attrs & 32 != 0
    vertical = attrs & 64 != 0
    pixels[horizontal] = pixels[horizontal, :, ::-1]
    pixels[vertical] = pixels[vertical, ::-1, :]
    colors = pal.reshape(-1, 4)[(attrs & 7)[:, None, None], pixels]
    return colors.reshape(-1, cols, 8, 8).transpose(0, 2, 1, 3).reshape(-1, cols * 8)


def compare(name, actual, expected, mask=None):
    if mask is None:
        mask = np.ones(actual.shape, dtype=bool)
    bad = (actual != expected) & mask
    if bad.any():
        y, x = np.argwhere(bad)[0]
        raise ValueError(f"{name}: {bad.sum()} mismatches, first at ({x},{y})")
    counts[name.split("/")[0]] += int(mask.sum())


def cgb(im):
    return words(np.asarray(im.convert("RGB")))


def ride_rows(stage):
    rows = ride_swatches()
    return rows[:6] + [rows[i] for i in ride_slots(stage)]


def ride():
    strips = []
    for n in range(22):
        bank = n + 6 if n < 17 else n - 17 + 162
        key = f"road{bank}"
        data = unit(key + ".c")
        if "cells" in data:
            cells = data["cells"].reshape(-1, 17)[data["offsets"] // 17].reshape(-1, 17, 17)
            source = np.concatenate((cells[:, :, :16].reshape(-1, 272), cells[:, :, 16]), axis=1)
        else:
            source = data[key].reshape(-1, 289)
        for j,column in enumerate(source):
            pals=ride_rows(min(63, (n*48+j)//16))
            strips.append(
                raster(column[:272], np.arange(17), column[272:], words(pals), 1)
            )
    actual = np.concatenate(strips, axis=1)
    compare("ride/whole route", actual, cgb(master("After School")[0]))

    ride_materials(actual)


def ride_materials(actual):
    """Check source ink identities in the linked pixels, including tile boundaries."""
    from after_school import scene_layers
    from prepare import rise_at

    fixed = dict(scene_layers())
    steel = fixed["Riveted water tower and bridge"]
    visible = np.ones(actual.shape, dtype=bool)
    for name, surface in reversed(fixed.items()):
        opaque = np.asarray(surface)[:, :, 3] != 0
        compare("ride materials/" + name, actual, cgb(surface), visible & opaque)
        visible &= ~opaque
    assert not visible.any()
    for y in range(132, actual.shape[0]):
        assert np.all(actual[y] == actual[y, 0]), f"broken curb at row {y}"
    # Inspect the visible lower face all the way across the rising timber deck.
    x = np.arange(4056,5929)
    y = np.array([101-rise_at(int(pos)) for pos in x])
    mask = np.asarray(steel)
    assert np.all(mask[y,x,3] == 255)
    compare("bridge/continuous deck joint", actual[y,x], words(mask[y,x,:3]))
    dusk = unit("ride_dusk.inc",148)["ride_dusk"].reshape(64,32).astype(int)
    # Every occurrence of a source ink must have one display color per stage,
    # even across neighboring tiles assigned to different hardware palettes.
    import json
    lighting=json.loads((ROOT/'art/ride/lighting.json').read_text())
    for stage,table in enumerate(dusk):
        rows=ride_rows(stage)
        expected=[]
        for row in rows:
            for rgb in row:
                day,night=[np.array(list(bytes.fromhex(c)))>>3 for c in lighting[bytes(rgb).hex()]]
                expected.append(words(((63-stage)*day+stage*night+31)//63*8))
        assert np.array_equal(table,expected),f"lighting at stage {stage}"
    for shift in (0,5,10):
        diffs=np.abs(np.diff((dusk >> shift) & 31, axis=0))
        # Only mask the exact accent slot on a change of offscreen users.
        for i in range(63):
            for slot,(old,new) in enumerate(zip(ride_slots(i),ride_slots(i+1)),6):
                if old != new:
                    diffs[i,4*slot:4*slot+4] = 0
        assert diffs.max()<=1


def maze_backdrop(room, im):
    """Details such as the broken beams live directly on the room master."""
    return cgb(im)[:128, :maze_map.rooms[room].width].copy()


def maze():
    plates = {}
    for i in range(12):
        plates.update(unit(f"mazerooms_{i}.c"))
    rooms = [i for i, r in enumerate(maze_map.rooms) if r and i not in (4, 7, 8)]
    for room, im, used in zip(rooms, master("Creel House and school"), master("Used thresholds"), strict=True):
        width = maze_map.rooms[room].width
        ids = plates[f"ids{room}"].astype(int)
        attrs = plates[f"attr{room}"]
        ids = np.where(attrs & 8, ids + 256, (ids + 128) % 256)
        got = raster(plates[f"pix{room}"], ids, attrs, plates[f"pal{room}"], width // 8)
        compare(f"maze/{room}", got, maze_backdrop(room, im))
        from maze_rooms import patches
        after = im.copy()
        after.alpha_composite(used)
        for key,x,y,x1,y1 in patches(room, im, after):
            tile,attr=plates[f"leaf{room}_{key}"].reshape(2,-1)
            tile=tile.astype(int)
            tile=np.where(attr & 8, tile+256, (tile+128)%256)
            got[8*y:8*y1,8*x:8*x1]=raster(plates[f"pix{room}"],tile,attr,plates[f"pal{room}"],x1-x)
        compare(f"used/{room}",got,maze_backdrop(room,after))


def journey():
    for r, name in enumerate(SOURCES):
        d = unit(f"journey_room_{r}.c")
        attrs = d["inks"]
        ids = d["terrain"].astype(int) + (attrs & 8).astype(int) * 32
        for i, im in enumerate(master("vecna/" + name)):
            cols = im.width // 8
            span = 16 * cols
            part = slice(i * span, (i + 1) * span)
            got = raster(d["patterns"], ids[part], attrs[part], d["colors"], cols)
            expected = cgb(im)[:128]
            compare(f"journey/{r}/{i}", got, expected)
            dim = raster(d["patterns"], ids[part], attrs[part], d["dimmed"], cols)
            compare(f"room fade/{r}/{i}", dim, (expected >> 1) & 0x3def)


def pinned(image, actor, atlas, expected):
    """Assemble the stationary portrait from the wall and four OBJ accents."""
    positions = atlas["pig_cameo_0"][1:].reshape(-1, 4)
    assert len(positions) <= 4, "Max leaves too few slots for a live fight"
    tiles = indices(atlas["pig_cameo_tiles"])
    inks = dict(zip((1, 2, 4), atlas["pig_cameo_inks"].reshape(3, 4)))
    for dx, dy, tile, attr in positions:
        x = int(dx) + BOUND_WORLD[0] - 32
        y = int(dy) + BOUND_WORLD[1] - 40
        bits = tiles[tile]
        if attr & 32:
            bits = bits[:, ::-1]
        if attr & 64:
            bits = bits[::-1]
        image[y:y+8, x:x+8][bits != 0] = inks[attr & 7][bits[bits != 0]]
    for (x, y), value in actor.items():
        expected[y + BOUND_WORLD[1] - 36, x + BOUND_WORLD[0] - 16] = words(tuple(bytes.fromhex(value)))


def school():
    actor = load(ROOT)[0]
    for n, name in [(0, "Main Hall"), (1, "Classrooms"), (2, "West Wing"), (6, "Snow Ball")]:
        d = unit(f"pig_scene_{n}.c")
        pal = d[f"pig_colors_{n}"]
        if n == 6:
            wall = pal.copy()
            atlas = unit("pig_data.c")
            wall[16:28] = atlas["pig_wall_colors"]
        base = d[f"pig_columns_{n}"].reshape(-1, 18, 2).transpose(1, 0, 2)
        for i, im in enumerate(master("piggy/" + name)):
            cells = base.copy()
            if n == 6 and i:
                for lo, hi, tile, attr in d["pig_variants_6"][1:].reshape(2, -1, 4)[i-1]:
                    y, x = divmod(int(lo) + 256*int(hi) - 0x9800, 32)
                    cells[y, x] = tile, attr
            pairs = cells.reshape(-1, 2)
            attrs = pairs[:, 1]
            ids = pairs[:, 0].astype(int) + (attrs & 8).astype(int) * 16
            got = raster(d[f"pig_patterns_{n}"], ids, attrs, pal, im.width // 8)
            expected = cgb(im)
            if n == 6 and i < 2:
                got[48:120] = raster(d["pig_patterns_6"], ids, attrs, wall, im.width // 8)[48:120]
                pinned(got, actor, atlas, expected)
            compare(f"school/{name}/{i}", got, expected)
        if n == 6:
            active = pal.copy()
            active[4:8] = words([(32, 40, 64), (72, 80, 104), (176, 64, 96), (248, 144, 136)])
            shafts = master("piggy/Vines and recoil")[0]
            raw = indices(d["pig_patterns_6"])
            for i, (from_id, attr, to_id, new_attr) in enumerate(
                d["pig_vine_cells"].reshape(-1, 4)
            ):
                phase, num = divmod(i, 130)
                if num < 90:
                    x = 2 + (num // 15) * 3
                    y = num % 15
                    cel = 15 if y & 1 else 7
                else:
                    x = (num - 90) % 20
                    y = 11 + (num - 90) // 20
                    cel = 14 if x & 1 else 8
                lower_wall = phase < 2 and y >= 6
                original = wall if lower_wall else pal
                displayed = active.copy()
                if lower_wall:
                    displayed[16:28] = wall[16:28]
                orig = original.reshape(-1, 4)[attr & 7][raw[int(from_id) + (128 if attr & 8 else 0)]]
                new = displayed.reshape(-1, 4)[new_attr & 7][
                    raw[int(to_id) + (128 if new_attr & 8 else 0)]
                ]
                alpha = np.asarray(shafts)[24:32, cel * 32 + 12 : cel * 32 + 20, 3]
                if num>=90:
                    strip=np.pad(np.asarray(shafts)[:,cel*32+12:cel*32+20,3],((0,8),(0,0)))
                    alpha=strip[y*8-67:y*8-59]
                keep = alpha == 0
                if phase < 2:
                    for xx, yy in actor:
                        px = xx + BOUND_WORLD[0] - 16 - 8 * x
                        py = yy + BOUND_WORLD[1] - 36 - 8 * y
                        if 0 <= px < 8 and 0 <= py < 8:
                            keep[py, px] = True
                compare("vine/exposed gym", new, orig, keep)


def moving_platforms():
    """Reconstruct the linked two-bank strips using hardware horizontal flip."""
    atlas = unit("storm_solid.inc", 182)
    maps = unit("storm_mover.inc", 111)
    tiles = indices(atlas["surface_tiles"])
    pairs = maps["moving_cells"].reshape(2, 8, 2, 7, 2)[:, :, :, ::-1, :]
    table = pairs[..., 0]
    assert np.all(pairs[0, ..., 1] == 4) and np.all(pairs[1, ..., 1] == 36)
    assert len(tiles) <= 161 and table.max() < len(tiles)
    shard, lift = master("runner/Drifting shards")
    assert table.max() < 128  # Opening overwrites only lift slots in bank 1.
    data = np.asarray(shard)
    src = (data[:, :, 0] // 85) * (data[:, :, 3] > 127)
    wide = np.concatenate((src[:, :24], src[:, 8:]), axis=1)
    for flip in (0, 1):
        for shift in range(8):
            cells = tiles[table[flip, shift]]
            if flip:
                cells = cells[:, :, :, ::-1]
            got = cells.transpose(0, 2, 1, 3).reshape(16, 56)
            want = np.zeros_like(got)
            want[:, shift:shift+48] = wide[:, ::-1] if flip else wide
            compare(f"moving platform/{flip}/{shift}", got, want)
    im = np.asarray(lift)
    half = (im[:,:24,0]//85)*(im[:,:24,3]>127)
    for down, rows in enumerate(maps["lift_cells"].reshape(17,4,12)):
        ids, attrs = rows[:,:6], rows[:,6:]
        assert np.all((attrs & ~np.uint8(32)) == 4 + (ids>=128)*8)
        got = np.where((attrs & 32)[:,:,None,None], tiles[ids][:,:,:,::-1], tiles[ids])
        got = got.transpose(0,2,1,3).reshape(32,48)
        want = np.zeros((32,48), dtype=np.uint8)
        want[down:down+16] = np.concatenate((half,half[:,::-1]),axis=1)
        assert np.all(want[down]) and not np.any(want[:down])
        compare(f"lift/{down}",got,want)


def storm_reference(final):
    """Composite the registered doorway onto the editable panorama in RGB555."""
    pal = words(swatches("storm-" + ("return" if final else "outbound")))
    sky, = master("runner/" + ("Return" if final else "Outbound") + " skies")
    door, = master("runner/" + ("Ward opening" if final else "Empty opening"))
    expected = cgb(sky)
    x = geometry(final)[0][-1][0] - 16
    src = np.full((104,88), pal[3,0], dtype=np.uint16)
    src[:80] = expected[:,x:x+88]
    src = np.where(np.asarray(door)[:,:,3] != 0, cgb(door), src)
    expected[:,x:x+88] = src[:80]
    return expected, src[80:]


def skyline(final):
    """Read the linked tagged pointers, including the three rows below the horizon."""
    pal = words(swatches("storm-" + ("return" if final else "outbound")))
    atlas = np.zeros((SKY_PAGES, 1024, 16), dtype=np.uint8)
    for page in range(SKY_PAGES):
        name = f"storm_tiles_{page}"
        bank = unit(name + ".c")[name].reshape(-1, 16)
        atlas[page,:len(bank)] = bank
    def unpack(data, table, height):
        cells = data[table].reshape(-1, height).T.ravel()
        bank = (cells >> 14) | ((cells & 8) >> 1)
        ids = 1024 * bank + ((cells >> 4) & 1023)
        return raster(atlas, ids, cells & 7, pal, len(cells)//height)
    bounds = boundaries(final)
    strips = []
    for s, (start, end) in enumerate(zip(bounds, bounds[1:])):
        data = unit(f"storm_sector_{int(final)*2+s}.c")
        sky = unpack(data, "sky_cells", 10)
        assert sky.shape == (80, (end-start+OVERLAP)*8)
        strips.append(sky)
    return strips, unpack(data, "door_cells", 3)


def storms():
    frames=master("runner/Rolling thunderheads")
    alpha=np.asarray(frames[0])[:,:,3]
    full=[];mixed=[]
    for y in range(0,104,8):
        for x in range(0,64,8):
            mask=alpha[y:y+8,x:x+8]
            if mask.all():full.append((x,y))
            elif mask.any():mixed.append((x,y))
    tiles=indices(unit("pursuit.inc",150)["rolling"]).reshape(-1,len(full),8,8)
    for bank,cel in zip(tiles,frames,strict=True):
        native=np.asarray(cel)[:,:,0]//85
        for tile,(x,y) in zip(bank,full,strict=True):
            compare("pursuit/body",tile,native[y:y+8,x:x+8])
    # Verify the actual AND/OR pairs against both possible source bits.
    brush = unit("storm_brush.inc", 0)["storm_brush"]
    assert brush[-1] == 255
    edge = unit("pursuit_shape.inc", 111)
    upper = brush[:-1].reshape(-1,34)
    lower = indices(edge["edge_lower"])
    assert len(upper) + len(lower) == len(mixed)
    for i,(x,y) in enumerate(mixed):
        visible = alpha[y:y+8,x:x+8] != 0
        cel = np.asarray(frames[0])[y:y+8,x:x+8,0]//85
        if y < 80:
            entry = upper[i]
            assert entry[0] == ((OVERLAP+x//8-7)*10+y//8)*2 and entry[1] == i
            for value in [0,255]:
                bits = (entry[2::2] & value) | entry[3::2]
                compare("pursuit/edge", indices(bits)[0], np.where(visible, cel, value//85))
        else:
            compare("pursuit/wisp", lower[i-len(upper)], np.where(visible, cel, 0))

    for final in (False, True):
        name = "Return" if final else "Outbound"
        strips, lower = skyline(final)
        got = np.hstack([s[:, OVERLAP*8:] for s in strips])
        expected, base = storm_reference(final)
        compare("sky/" + name, got, expected)
        compare("opening/" + name, lower, base)
        # Verify the portion of the preceding map page sampled through each
        # mixed cel, including the six heads immediately after the crossing.
        for start, strip in zip(boundaries(final)[1:], strips[1:]):
            for dx, y in mixed:
                if y >= 80:
                    continue
                for col in range(dx//8 - 7, 0):
                    sx = (start+col)*8
                    ix = (OVERLAP+col)*8
                    compare("pursuit/previous", strip[y:y+8,ix:ix+8], got[y:y+8,sx:sx+8])


def school_objects():
    from piggyart import SPRITE_INKS, OBJ_BASE

    atlas = unit("pig_data.c")
    def resident(hall):
        return np.concatenate((indices(atlas["pig_obj_tiles"]), indices(atlas["pig_hall_tiles" if hall else "pig_boss_tiles"])))
    palettes = [
        np.asarray(
            [[0, 0, 0, 0], *[list(bytes.fromhex(c[1:])) + [255] for c in row]], dtype="uint8"
        )
        for row in SPRITE_INKS
    ]

    def check_cel(name, actual, im, ink):
        data = np.asarray(im)
        expected = palettes[ink][actual]
        compare(name, np.all(expected == data, axis=2), np.ones(actual.shape, dtype=bool))

    # Leave room on the same scanline for a cast and a fully extended
    # hazard. The two low sweep strips have a tighter budget at the feet.
    def row_budget(key, limits):
        pieces = atlas[key]
        y = pieces[2::3]
        counts = np.bincount(y // 8, minlength=4)
        assert pieces.size == 1 + 3 * int(pieces[0])
        assert not np.any(y % 8) and np.all(counts <= limits), (key, counts)

    for i in range(8):
        row_budget(f"pig_pose_{i}", 4)
    for i in (9, 10, 11, 12):
        row_budget(f"pig_motion_{i}", 3)  # Hallway landings overlap the next enemy
    for i in range(22, 28):
        row_budget(f"pig_pose_{i}", (3, 3, 2, 2) if i in (23, 25) else 3)
    for i in range(5):
        row_budget(f"pig_motion_{i}", 3)
    row_budget("pig_pose_34", 1)  # Eleven's ripple
    row_budget("pig_motion_5", 2)  # Floor sweep
    row_budget("pig_motion_6", 1)  # Falling tip
    row_budget("pig_motion_13", 1)  # Sliding tip

    f = master("piggy/School fighters")[0]
    fx = master("piggy/Characters and powers")[0]
    inks = (
        [0] * 8
        + [1] * 9
        + [2] * 5
        + [3] * 6
        + [4] * 2
        + [7, 7, 5, 5, 5, 6, 5, 6, 6, 6, 6, 6, 4, 1]
    )
    for i, ink in enumerate(inks):
        parts = atlas[f"pig_pose_{i}"]
        if i < 8:
            # Eleven has independent skin, fabric and denim objects.
            # Reconstruct them with the actual OBJ inks in the cartridge.
            actual = np.full((32, 24), 0xffff, dtype=np.uint16)
            obj = atlas["pig_obj_colors"].reshape(8, 4)
            for offset, y, slot in parts[1:].reshape(-1, 3):
                x = offset & 31
                ink = (0, 7, 5)[offset >> 5]
                tile = resident(True)[int(slot) - OBJ_BASE]
                dest = actual[y:y+8, x:x+8]
                assert np.all(dest[tile != 0] == 0xffff)
                dest[tile != 0] = obj[ink][tile[tile != 0]]
            cel = f.crop((i*24, 0, i*24 + 24, 32))
            compare(f"Eleven/{i}", actual, np.where(np.asarray(cel)[:, :, 3], cgb(cel), 0xffff))
            continue
        if not parts[0]:
            continue
        main = resident(8 <= i < 22)
        canvas = np.zeros((32, 24), dtype="uint8")
        for x, y, slot in parts[1:].reshape(-1, 3):
            canvas[y : y + 8, x : x + 8] = main[int(slot) - OBJ_BASE]
        ox = i % 8 * 24
        oy = i // 8 * 32
        im = f if i < 28 or i == 31 or i >= 43 else fx
        check_cel(f"combat cels/{i}", canvas, im.crop((ox, oy, ox + 24, oy + 32)), ink)
    motion = master("piggy/Vines and recoil")[0]
    for i in range(20):
        corridor = 9 <= i <= 12
        main = resident(corridor)
        pool = "pig_defeat_tiles" if i >= 16 else "pig_recoil_tiles" if corridor else "pig_arena_tiles"
        secondary = indices(atlas[pool])
        offset = 4 if corridor else len(atlas["pig_cameo_tiles"]) // 16
        canvas = np.zeros((32, 32), dtype="uint8")
        for location, y, slot in atlas[f"pig_motion_{i}"][1:].reshape(-1, 3):
            x = location & 31
            patch = secondary[int(slot) - offset] if location & 128 else main[int(slot) - OBJ_BASE]
            dest = canvas[y : y + 8, x : x + 8]
            dest[patch != 0] = patch[patch != 0]
        ink = 1 if i in (9, 10) else 2 if i in (11, 12) else 3
        check_cel(f"combat cels/motion {i}", canvas, motion.crop((i * 32, 0, i * 32 + 32, 32)), ink)


def journey_actors():
    from journey_actors import MAX_POSES
    import json

    shared = unit("vecna_plates.c")
    colors = shared["journey_obj_colors"].reshape(8, 4)
    def check(name, im, tiles, parts):
        # RGB555 occupies only 15 bits, leaving 0xffff as transparent.
        actual = np.full((im.height, im.width), 0xffff, dtype=np.uint16)
        for x, y, tile, attr in parts:
            pixels = tiles[tile]
            region = actual[y:y+8, x:x+8]
            visible = pixels != 0
            assert np.all(region[visible] == 0xffff)
            region[visible] = colors[attr & 7][pixels[visible]]
        expected = np.where(np.asarray(im)[:, :, 3], cgb(im), 0xffff)
        compare(name, actual, expected)

    holly_rows = []
    max_rows = {}
    offsets = shared["holly_offsets"]
    pieces = shared["holly_parts"].reshape(-1, 4)
    tiles = indices(shared["holly_tiles"])
    for i, im in enumerate(master("vecna/holly")):
        pose = pieces[offsets[i]:offsets[i+1]]
        holly_rows.append(pose[:, 1].astype(int)-31)
        assert len(pose) <= 16 and np.all(pose[:, 3] & 8)
        check(f"companion/{i}", im, tiles, pose)
    atlas = next(frames(ROOT/"art/Max-FINAL-All-Poses.ase"))[0]
    poses = json.loads((ROOT/"art/animation-map.json").read_text())["frames"]
    banks = {b:unit(f"pose{b}.c") for b in {i//10 for i in MAX_POSES}}
    for i in MAX_POSES:
        x,y,w,h = poses[i]["rect"]
        bank = banks[i//10]
        parts = [(xx, yy, j, attr) for j,(xx,yy,attr) in enumerate(bank[f"jp{i}"].reshape(-1,3))]
        max_rows[i] = [int(yy)-poses[i]["anchor"][1] for xx,yy,j,attr in parts]
        # Max has the first 24 slots. Holly takes the rest.
        assert len(parts) <= 24
        check(f"companion-max/{i}", atlas.crop((x,y,x+w,y+h)), indices(bank[f"jt{i}"]), parts)

    def check_pair(max_pose, holly_pose, height_difference):
        rows = list(max_rows[max_pose]) + list(holly_rows[holly_pose] + height_difference)
        peak = max(sum(top <= line < top+8 for top in rows) for line in range(min(rows),max(rows)+8))
        if peak > 10:
            raise ValueError(f"OBJ scanline overflow: Max {max_pose}, Holly {holly_pose}, dy {height_difference}")

    for partner in (0, 4, 5):
        for pose in range(12):
            check_pair(pose, partner, 0)
        for step in range(12):
            check_pair(4 + step//2, partner, 1 + step//2)
    for pose in range(32, 36):
        check_pair(pose, 0, 0)
    # Holly waits at ground level throughout Max's descent.
    for depth in range(37):
        check_pair(38 if depth & 8 else 36, 0, -depth)


def boards():
    d = unit("holly_stone_art.h", 194)
    slots = d["floor_map"].astype(int) + (d["floor_attr"] & 8).astype(int) * 32
    actual = raster(d["board_patterns"], slots, d["floor_attr"], d["board_colors"], 20)
    compare("stone board/floor", actual, cgb(master("vecna/journey/Shaft floor")[0]))
    pieces = indices(d["piece_patterns"])
    colors = d["piece_colors"].reshape(-1, 4)
    offsets = unit("holly_stone_layout.h", 228)["detail_x"]
    for i, im in enumerate(master("vecna/journey/Shaft pieces")):
        size = 16 if i < 7 else 8
        first = 4*i if i < 7 else 28+i-7
        cell = np.asarray(im)[:size, :size]
        actual = np.zeros((size, size), dtype=np.uint16)
        for j in range((size//8)**2):
            owner = (0 if i==0 else 2) + j//2 if i<7 else (5,5,7)[i-7]
            tile = pieces[first+j]
            x, y = 8*(j%2), 8*(j//2)
            actual[y:y+8,x:x+8] = colors[owner, tile]
        if 1 <= i <= 6:
            for half, owner in enumerate((4, 6)):
                index = (i-1)*2+half
                tile = pieces[31+index]
                x,y = int(offsets[index]),8*half
                strip = actual[y:y+8,x:x+8]
                assert not (strip[tile != 0]).any()
                strip[tile != 0] = colors[owner, tile[tile != 0]]
        assert np.array_equal(actual != 0, cell[:, :, 3] != 0)
        compare("stone board/piece " + str(i), actual, words(cell))
    # Compare the fixed outer housing across every field of view and optical pan.
    from PIL import Image, ImageDraw

    mask = Image.new("1", (160, 120), 1)
    ImageDraw.Draw(mask).ellipse((25, 5, 134, 114), fill=0)
    bezel = None
    lenses = [unit(f"holly_zoom_{z}.h", 228+z) for z in (1, 2, 3)]
    common, near, far = [d["scope_patterns"].reshape(-1,16) for d in lenses]
    for zoom, d in enumerate(lenses + [unit("holly_confirm.h", 195)], 1):
        name = f"{zoom}x" if zoom < 4 else "fixed"
        if zoom < 4:
            # Reconstruct the two banks as seen by the selected LCD mode.
            patterns = np.full((512,16), -1, dtype=int)
            patterns[128:256] = common[:128]
            patterns[384:384+len(common)-128] = common[128:]
            if zoom == 3:
                patterns[256:384] = far[:128]
                patterns[64:64+len(far)-128] = far[128:]
            else:
                patterns[:128] = near[:128]
                patterns[256:256+len(near)-128] = near[128:]
        else:
            patterns = d["board_patterns"].reshape(-1,16)
        for frame, (ids, attrs) in enumerate(
            zip(d["scope_maps"].reshape(-1, 300), d["scope_attrs"].reshape(-1, 300))
        ):
            # Palette/ink pairs distinguish an unchanged shade from a changed owner.
            pal = np.arange(32, dtype=np.uint8)
            slots = ids.astype(int) + (attrs & 8).astype(int) * 32
            assert np.min(patterns[slots]) >= 0, (name,frame)
            pixels = raster(patterns.astype("u1"), slots, attrs, pal, 20)
            if bezel is None:
                bezel = pixels.copy()
            compare("scope bezel/" + name, pixels, bezel, np.asarray(mask))


if __name__ == "__main__":
    open_rom(sys.argv[1])
    ride()
    maze()
    journey()
    school()
    storms()
    moving_platforms()
    school_objects()
    journey_actors()
    boards()
    print("Verified RGB555 pixels by family", dict(counts))
    print("Total comparisons", sum(counts.values()))
