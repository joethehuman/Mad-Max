"""Share the native raster palettes across the whole drawing, including the portrait."""
import numpy as np

from encode import (ATTRS_SIZE, LUT, PALETTES_OFFSET, PALETTES_SIZE, SCANLINE_GROUPS,
                    TILES_SIZE, decode, write_palettes, write_tiles)
from stable import fit_palettes, nearest


def initial_attributes(frame):
    # Each 8x8 tile uses one attribute. Estimate the match between tiles using
    # four pens per pair of scanlines, even where foreground crosses scenery.
    strips = frame.reshape(18, 8, 20, 8, 3).transpose(0, 2, 1, 3, 4).reshape(18, 20, 4, 16, 3)
    order = np.argsort(strips @ [2, 4, 1], axis=-1)
    pens = np.take_along_axis(strips, order[..., [1, 5, 10, 14], None], axis=3)
    for _ in range(4):
        delta = strips[..., None, :] - pens[:, :, :, None, :, :]
        closest = np.einsum("...c,...c->...", delta, delta).argmin(-1)
        for pen in range(4):
            assigned = closest == pen
            count = assigned.sum(-1)
            sums = (strips * assigned[..., None]).sum(3)
            means = (sums / np.maximum(count, 1)[..., None]).astype(np.int32)
            np.copyto(pens[:, :, :, pen, :], means, where=(count > 0)[..., None])

    distances = np.empty((18, 20, 20))
    for column in range(20):
        delta = strips[..., None, :] - pens[:, column, None, :, None, :, :]
        error = np.einsum("...c,...c->...", delta, delta).min(-1)
        distances[:, :, column] = error.mean((2, 3)) + .20 * error.max(2).mean(2)

    attributes = np.empty((18, 20), np.int32)
    for row, distance in enumerate((distances + distances.transpose(0, 2, 1)) * .5):
        members = np.arange(20)
        sizes = np.ones(20)
        np.fill_diagonal(distance, np.inf)
        for _ in range(20 - 8):
            left, right = np.unravel_index(distance.argmin(), distance.shape)
            merged = (distance[left] * sizes[left] + distance[right] * sizes[right]) / (sizes[left] + sizes[right])
            distance[left] = merged
            distance[:, left] = merged
            distance[right, :] = distance[:, right] = distance[left, left] = np.inf
            sizes[left] += sizes[right]
            members[members == right] = left
        attributes[row] = np.unique(members, return_inverse=True)[1]
    return attributes.ravel()


def initial_palettes(groups, pixels):
    order = np.lexsort((pixels @ [2, 4, 1], groups))
    group_count = PALETTES_SIZE // 8
    starts = np.searchsorted(groups[order], np.arange(group_count + 1))
    offsets = np.maximum(np.diff(starts) - 1, 0)
    ranks = starts[:-1, None] + (offsets[:, None] * [.04, .32, .64, .96]).astype(np.int32)
    return LUT[pixels[order[np.minimum(ranks, len(order) - 1)]] >> 3]


def tile_cost(errors, weights):
    tile_errors = (errors * weights).reshape(18, 8, 20, 8).transpose(0, 2, 1, 3)
    # Also penalize an individual bad scanline. Averaging a stripe over its
    # whole tile otherwise makes it cheap to paint a blue wall with jacket ink.
    return (tile_errors.mean((2, 3)) + .40 * tile_errors.mean(3).max(2)
            + .12 * tile_errors.max((2, 3))).ravel()


def fit_portrait(frame, eyes):
    rows, columns = np.indices((144, 160), dtype=np.int32)
    tiles = (rows // 8 * 20 + columns // 8).ravel()
    flat_rows = rows.ravel()
    left_x, left_y, right_x, right_y = eyes
    cx, cy = (left_x + right_x) / 2, (left_y + right_y) / 2
    face = np.exp(-((columns - cx) / 14) ** 4 - ((rows - cy - 4) / 12) ** 4)
    eye_weights = sum(np.exp(-((columns - x) / 3) ** 2 - ((rows - y) / 2.6) ** 2)
                      for x, y in [(left_x, left_y), (right_x, right_y)])
    weights = (1 + 2 * face + 3 * eye_weights).ravel()

    source = np.asarray(frame, dtype=np.int32)
    pixels = source.reshape(-1, 3)
    attributes = initial_attributes(source)
    palettes = initial_palettes(SCANLINE_GROUPS[flat_rows, attributes[tiles]], pixels)
    best_error = np.inf
    for _ in range(7):
        groups = SCANLINE_GROUPS[flat_rows, attributes[tiles]]
        for _ in range(4):
            palettes = fit_palettes(groups, pixels, weights, palettes)
        indices, errors = nearest(groups, pixels, palettes)
        loss = tile_cost(errors, weights).sum()
        if loss < best_error:
            best_error = loss
            best = attributes, indices, palettes
        costs = [tile_cost(nearest(SCANLINE_GROUPS[flat_rows, attr], pixels, palettes)[1], weights)
                 for attr in range(8)]
        updated = np.argmin(costs, axis=0)
        if np.array_equal(updated, attributes):
            break
        attributes = updated

    attributes, indices, palettes = best
    bank = bytearray(PALETTES_OFFSET + PALETTES_SIZE)
    padded = np.frombuffer(bank, np.uint8, ATTRS_SIZE, TILES_SIZE).reshape(18, 32)
    padded[:, :20] = attributes.reshape(18, 20) | ((np.arange(18)[:, None] >= 9) * 8)
    write_tiles(bank, indices.reshape(144, 160))
    write_palettes(bank, palettes)
    groups, pens, colors = decode(bank)
    return bytes(bank), colors[groups, pens].astype(np.uint8)
