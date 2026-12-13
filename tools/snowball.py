"""Pack the editable Snow Ball backgrounds and their LCD references."""
import numpy as np

from export_ase import frames
from palette import BUILD, ROOT, array, file, rgb555, tilebytes
from snowball_palettes import LIGHTING, TITLE, gym_palette
# These two cels belong to the existing film master. Live combat uses its
# own skin tones and must never change the film's indexed pixels.
CAST_INKS = ("241926", "a64f63", "ffac9e")


def background(image, stage, patterns):
    bg = np.asarray(image)
    tile_ids, attrs = [], []
    for y in range(0, 144, 8):
        for x in range(0, 160, 8):
            palette = 0 if stage == 4 else gym_palette(x, y)
            colors = TITLE if stage == 4 else LIGHTING[stage][palette]
            pixels = bg[y:y+8, x:x+8, :3]
            matches = (pixels[:, :, None, :] == colors).all(axis=3)
            if not matches.any(axis=2).all():
                return None
            tile = tilebytes(matches.argmax(axis=2))
            index = patterns.setdefault(tile, len(patterns))
            if index<256:
                tile_ids.append((index+128) & 255)
                attrs.append(palette)
            else:
                # Keep $8800–$90ff free in bank 1 for the shared dialogue font.
                tile_ids.append(index-256+16)
                attrs.append(palette | 8)
    return bytes(tile_ids), bytes(attrs)



def gym_cast(patterns):
    # During the pin, Max's recoil needs nine OBJs on one scanline.
    # The held cast fills the twelve background cells of the dark doorway.
    atlas = bytearray(12*16)
    patch_tiles, patch_attrs = [], []
    inks = [(0,0,0,0), *[(*bytes.fromhex(c),255) for c in CAST_INKS]]
    for pose,(image,_) in zip((22,25),frames(ROOT/'art/piggy/Gym film cast.aseprite'), strict=True):
        grid=[]
        for y in range(0,32,8):
            for x in range(0,24,8):
                cell=image.crop((x,y,x+8,y+8))
                grid.append(tilebytes([inks.index(v) for v in cell.getdata()]))
        if pose == 22:
            # OBJ 1 uses dark, highlight, midtone in the approved Max palette.
            for i, cell in enumerate(grid):
                for row in range(0,16,2):
                    low,high=cell[row:row+2]
                    atlas[16*i+row:16*i+row+2]=bytes((low^high,high))
        else:
            for cell in grid:
                index=patterns.setdefault(cell,len(patterns))
                patch_tiles.append((index+128)&255 if index<256 else index-256+16)
                patch_attrs.append(7 if index<256 else 15)
    return (array('snow_vecna',atlas)+array('snow_cast_tiles',patch_tiles)
            +array('snow_cast_attrs',patch_attrs))


def compile_film():
    patterns = {}
    art = list(frames(ROOT/'art/Snow Ball.aseprite'))
    if len(art) != len(LIGHTING)+1:
        raise ValueError('Snow Ball needs four lighting plates and a chapter card')
    maps, pixels = [], []
    for stage,(image,_) in enumerate(art):
        if image.size != (160,144) or image.getextrema()[3] != (255,255):
            raise ValueError('Snow Ball plates must fill the 160 × 144 LCD')
        encoded = background(image,stage,patterns)
        if encoded is None:
            raise ValueError(f'Snow Ball plate {stage} uses an ink outside its hardware palette')
        if 0<stage<len(LIGHTING) and encoded != maps[0]:
            raise ValueError('Gym lighting plates must share the same tile geometry')
        maps.append(encoded)
        pixels.append(np.asarray(image)[:,:,:3] & 248)

    # Transparent cast pixels take the same dark ink as the empty doorway.
    door=pixels[3][56:88,104:128]
    if not (door == (np.asarray(LIGHTING[3][7][0]) & 248)).all():
        raise ValueError('The cast needs the dark doorway behind all twelve cells')
    cast=gym_cast(patterns)
    # Font glyphs start at signed tile 208. The second BG bank starts at
    # signed tile 16, leaving room even when the font wraps past tile 255.
    if len(patterns)>368:
        raise ValueError(f'Snow Ball VRAM budget exceeded with {len(patterns)} BG tiles')
    bg_data = b''.join(patterns)
    gym, card = maps[0], maps[-1]
    tiles = [array(name,data) for name,data in (
        ('snow_tiles0',bg_data[:4096]), ('snow_tiles1',bg_data[4096:] or b'\0'),
        ('snow_gym_map',gym[0]), ('snow_gym_attr',gym[1]),
        ('snow_title_map',card[0]), ('snow_title_attr',card[1]),
    )]
    for bank,size in enumerate((min(4096,len(bg_data)),max(0,len(bg_data)-4096))):
        tiles.append(f'const uint16_t snow_tiles{bank}_size={size};\n')
    file(62,'snowball_tiles',''.join(tiles))
    palettes = [rgb555(rgb) for plate in (*LIGHTING,(TITLE,)) for ramp in plate for rgb in ramp]
    file(61,'snowball_art',array('snow_bg_pal',palettes,'uint16_t') + cast)
    np.savez_compressed(BUILD/'snowball-lcd.npz',frames=np.stack(pixels))
    print(f'Snow Ball: {len(art)} lighting and title plates, {len(patterns)} BG tiles')


if __name__=='__main__':
    compile_film()
