"""Fit the moving face directly to native RGB555 before fitting the rest of each row."""
import numpy as np

from encode import ATTRS_SIZE, SCANLINE_GROUPS, TILES_SIZE, decode, write_palettes, write_tiles
from stable import fit_palettes, nearest


def fit_portrait(payload, frame, eyes):
    rows, columns = np.indices((144, 160))
    flat_rows = rows.ravel()
    tiles = (rows // 8 * 20 + columns // 8).ravel()
    source = np.asarray(frame, dtype=np.int32).reshape(-1, 3)
    left_x, left_y, right_x, right_y = eyes
    cx, cy = (left_x + right_x) / 2, (left_y + right_y) / 2
    radius = max(12, (right_x - left_x) * 1.15)
    face = ((columns - cx) / radius)**2 + ((rows - cy - 4) / radius)**2 < 1
    face_tiles = face.reshape(18, 8, 20, 8).sum((1, 3)) >= 3
    in_face_tiles = face_tiles.ravel()[tiles]
    weights = 1.0 + 5 * face.ravel()

    bank = bytearray(payload)
    padded = np.frombuffer(bank, np.uint8, ATTRS_SIZE, TILES_SIZE).reshape(18, 32)
    attrs = (padded[:, :20] & 7).ravel()
    _, _, colors = decode(bank)
    # Neighboring facial tiles get independent groups. A window or a green sleeve
    # on the same scanline must not consume the four pens available to an eyelid.
    spatial_groups = np.broadcast_to(np.arange(20) % 8, face_tiles.shape)
    attrs[face_tiles.ravel()] = spatial_groups[face_tiles]
    groups = SCANLINE_GROUPS[flat_rows, attrs[tiles]]
    face_groups = groups[in_face_tiles]
    reserved = np.bincount(face_groups, minlength=len(colors)) > 0

    def fit(ids, pixels, mass, palettes):
        for _ in range(6):
            palettes = fit_palettes(ids, pixels, mass, palettes)
        return palettes

    for group in np.flatnonzero(reserved):
        samples = source[in_face_tiles & (groups == group)]
        order = np.argsort(samples @ np.array([.28, .56, .16]))
        selection = np.rint((len(order) - 1) * np.array([.04, .30, .65, .93])).astype(int)
        colors[group] = samples[order[selection]]
    colors = fit(face_groups, source[in_face_tiles], weights[in_face_tiles], colors)
    for _ in range(4):
        costs = np.empty((360, 8))
        for attribute in range(8):
            _, residual = nearest(SCANLINE_GROUPS[flat_rows, attribute], source, colors)
            costs[:, attribute] = np.bincount(tiles, weights=residual, minlength=360)
        attrs[~face_tiles.ravel()] = costs.argmin(1)[~face_tiles.ravel()]
        groups = SCANLINE_GROUPS[flat_rows, attrs[tiles]]
        updated = fit(groups, source, weights, colors)
        updated[reserved] = colors[reserved]
        colors = updated
    indices, _ = nearest(groups, source, colors)
    padded[:, :20] = (padded[:, :20] & 8) | attrs.reshape(18, 20)
    write_tiles(bank, indices.reshape(144, 160))
    write_palettes(bank, colors)
    groups, indices, colors = decode(bank)
    return bytes(bank), colors[groups, indices].astype(np.uint8)
