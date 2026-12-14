"""Encode camera shots with color-stable scenery and adaptive actor palettes."""
from heapq import merge

import numpy as np

from encode import ATTRS_SIZE, LUT, SCANLINE_GROUPS, TILES_SIZE, decode, write_palettes, write_tiles


def histogram(groups, samples):
    """Combine identical RGB observations within the same pixel or hardware group."""
    samples = samples.astype(np.uint64)
    rgb = samples[..., 0] << 16 | samples[..., 1] << 8 | samples[..., 2]
    keys, count = np.unique(rgb | (groups.astype(np.uint64) << 24), return_counts=True)
    colors = np.stack([(keys >> shift) & 255 for shift in (16, 8, 0)], axis=1)
    return (keys >> 24).astype(np.int32), colors.astype(np.int32), count


def worst_colors(groups, priority, group_count):
    """Choose the most poorly represented observation in each occupied group."""
    maxima = np.zeros(group_count)
    np.maximum.at(maxima, groups, priority)
    winners = np.flatnonzero((priority > 0) & (priority == maxima[groups]))
    choices = np.full(group_count, len(groups), np.int32)
    np.minimum.at(choices, groups[winners], winners)
    return choices


def nearest(groups, colors, palettes):
    indices = np.zeros(len(colors), np.uint8)
    errors = np.full(len(colors), 3 * 255 * 255 + 1, np.int32)
    for pen in range(4):
        delta = palettes[groups, pen] - colors
        distance = np.einsum("ij,ij->i", delta, delta)
        indices[distance < errors] = pen
        np.minimum(errors, distance, out=errors)
    return indices, errors


def fit_palettes(groups, colors, weights, palettes, fixed=None):
    indices, errors = nearest(groups, colors, palettes)
    assignments = groups * 4 + indices
    size = len(palettes) * 4
    mass = np.bincount(assignments, weights=weights, minlength=size)
    used = mass > 0
    sums = np.stack([np.bincount(assignments, weights=weights * colors[:, c], minlength=size)
                     for c in range(3)], axis=1)
    means = sums[used] / mass[used, None]
    pens = palettes.reshape(-1, 3).copy()
    pens[used] = LUT[np.abs(means[:, :, None] - LUT).argmin(axis=2)]

    # Reseed an unused pen from the worst represented color. A moving character
    # can then introduce colors absent from the converter's initial drawing.
    empty = (~used).reshape(-1, 4)
    if fixed is not None:
        empty &= ~fixed
    active = np.flatnonzero((mass.reshape(-1, 4).sum(axis=1) > 0) & empty.any(axis=1))
    if len(active):
        priority = errors * weights
        candidates = worst_colors(groups, priority, len(palettes))
        active = active[candidates[active] < len(groups)]
        new_pen = empty[active].argmax(axis=1)
        means = colors[candidates[active]]
        pens[active * 4 + new_pen] = LUT[np.abs(means[:, :, None] - LUT).argmin(axis=2)]
    fitted = pens.reshape(-1, 4, 3)
    if fixed is not None:
        fitted[fixed] = palettes[fixed]
    return fitted


def fit_attributes(rows, tiles, colors, weights, groups, palettes):
    errors = np.empty((360, 8))
    for attribute in range(8):
        _, distance = nearest(groups[rows, attribute], colors, palettes)
        errors[:, attribute] = np.bincount(tiles, weights=distance * weights, minlength=360)
    return errors.argmin(axis=1)


def seed_foreground(groups, colors, palettes, fixed):
    """Start unused pens at colors that this frame's fixed pens cannot represent."""
    trained = palettes.copy()
    groups, colors, count = histogram(groups, colors)
    errors = np.full(len(colors), 3 * 255 ** 2 + 1, np.int32)
    for pen in range(4):
        delta = palettes[groups, pen] - colors
        distance = np.einsum("ij,ij->i", delta, delta)
        np.minimum(errors, np.where(fixed[groups, pen], distance, errors), out=errors)
    ready = fixed.copy()
    for _ in range(4):
        priority = errors * np.sqrt(count)
        choices = worst_colors(groups, priority, len(palettes))
        use = np.flatnonzero((choices < len(colors)) & ~ready.all(axis=1))
        new_pen = (~ready[use]).argmax(axis=1)
        means = colors[choices[use]]
        trained[use, new_pen] = LUT[np.abs(means[:, :, None] - LUT).argmin(axis=2)]
        ready[use, new_pen] = True
        selected = np.zeros((len(palettes), 3), np.int32)
        selected[use] = trained[use, new_pen]
        delta = selected[groups] - colors
        distance = np.einsum("ij,ij->i", delta, delta)
        changed = np.zeros(len(palettes), bool)
        changed[use] = True
        np.minimum(errors, np.where(changed[groups], distance, errors), out=errors)
    return trained


def fit_foreground(frame, exposed, plate_pens, shared_attributes, shared_palettes, by_row, initial, weights):
    # Every stationary source pixel keeps the RGB555 chosen by the shot-wide fit.
    # Other pens and tiles can track the actors independently in each cel.
    rows, cols = np.indices((144, 160))
    tiles = (rows // 8 * 20 + cols // 8).ravel()
    rows = rows.ravel()
    rgb = frame.reshape(-1, 3)
    attributes = shared_attributes.copy()
    groups = by_row[rows, attributes[tiles]]
    target = shared_palettes[groups[exposed], plate_pens[exposed]]
    if initial is not None:
        has_plate = np.zeros(360, bool)
        has_plate[tiles[exposed]] = True
        attributes[~has_plate] = initial[~has_plate]
        groups = by_row[rows, attributes[tiles]]
    palettes = shared_palettes.copy()
    static_pens = plate_pens[exposed].copy()
    fixed = np.zeros(palettes.shape[:2], dtype=bool)
    fixed[groups[exposed], static_pens] = True
    palettes = seed_foreground(groups, rgb, palettes, fixed)
    for turn in range(4):
        groups = by_row[rows, attributes[tiles]]
        for _ in range(4):
            palettes = fit_palettes(groups, rgb, weights, palettes, fixed)
        if turn == 3:
            break
        candidates = np.empty((360, 8))
        for attribute in range(8):
            option = by_row[rows, attribute]
            _, error = nearest(option, rgb, palettes)
            _, plate_error = nearest(option[exposed], target, palettes)
            # A single changed LCD background color invalidates the entire tile.
            cost = error.astype(np.float64)
            cost[exposed] = np.where(plate_error == 0, 0, np.inf)
            candidates[:, attribute] = np.bincount(tiles, weights=cost * weights, minlength=360)
        updated = candidates.argmin(axis=1)
        if np.array_equal(updated, attributes):
            break
        attributes = updated
        groups = by_row[rows, attributes[tiles]]
        static_pens, error = nearest(groups[exposed], target, palettes)
        if error.any():
            raise ValueError("Shot tile changed the color of a visible plate pixel")
        fixed.fill(False)
        fixed[groups[exposed], static_pens] = True
    return attributes, palettes, static_pens


def fit_cel(frame, visible, plate_pens, shared_attrs, shared_colors, seed_attrs):
    """Try different tile groupings on the actors and score their color and contours."""
    rows = np.arange(144)[:, None]
    source = frame.astype(np.int32)
    rgb = source.reshape(-1, 3)
    contrast = np.zeros((144, 160), np.int32)
    for axis in (0, 1):
        gradient = np.diff(source, axis=axis, prepend=np.take(source, [0], axis=axis))
        contrast = np.maximum(contrast, np.abs(gradient).max(axis=2))
    edge_weights = 1.0 + np.minimum(contrast.ravel(), 100) / 50
    # The middle drawing's native map follows spatial regions. Trying both
    # directions avoids a plate-colored group stranding an entering face.
    trials = ((None, np.ones(len(rgb))), (seed_attrs, edge_weights),
              (np.tile(np.arange(20) * 8 // 20, 18)[::-1], edge_weights))
    best = float("inf")
    for initial, weights in trials:
        attrs, colors, pinned = fit_foreground(
            frame, visible, plate_pens, shared_attrs, shared_colors, SCANLINE_GROUPS, initial, weights)
        pixel_attrs = attrs.reshape(18, 20).repeat(8, 0).repeat(8, 1)
        groups = SCANLINE_GROUPS[rows, pixel_attrs].ravel()
        pens, _ = nearest(groups, rgb, colors)
        pens[visible] = pinned
        residual = (colors[groups, pens] - rgb).reshape(144, 160, 3)
        color_error = np.mean(residual ** 2)
        edge_error = sum(np.mean(np.diff(residual, axis=axis) ** 2) for axis in (0, 1))
        score = color_error + 0.35 * edge_error
        if score < best:
            best, selected = score, (attrs, colors, pens)
    return selected


def pack_shot(template, frames):
    """Fit one shot, holding each stationary source pixel at a reproducible native color."""
    frames = np.asarray(frames, np.uint8)
    # Stabilize only pixels whose actual source RGB stays fixed through the shot.
    # All other pixels retain frame-specific pens for actors, props and light.
    plate = frames[0]
    visible = (frames == plate).all(axis=(0, 3))
    positions, colors, count = histogram(np.arange(160 * 144).reshape(144, 160), frames)
    # Give brief poses and lettering enough weight alongside the repeated plate.
    weights = np.sqrt(count)
    rows = positions // 160
    tiles = rows // 8 * 20 + positions % 160 // 8
    by_row = SCANLINE_GROUPS
    attrs = np.frombuffer(template[TILES_SIZE:TILES_SIZE + ATTRS_SIZE], np.uint8).reshape(18, 32).copy()
    attributes = (attrs[:, :20].ravel() & 7).astype(np.int32)
    seed_attributes = attributes.copy()
    _, _, palettes = decode(template)

    for _ in range(4):
        groups = by_row[rows, attributes[tiles]]
        for _ in range(3):
            palettes = fit_palettes(groups, colors, weights, palettes)
        updated = fit_attributes(rows, tiles, colors, weights, by_row, palettes)
        if np.array_equal(attributes, updated):
            break
        attributes = updated
    groups = by_row[rows, attributes[tiles]]
    for _ in range(4):
        palettes = fit_palettes(groups, colors, weights, palettes)

    pixel_attributes = attributes.reshape(18, 20).repeat(8, 0).repeat(8, 1)
    native_groups = by_row[np.arange(144)[:, None], pixel_attributes]
    fixed_pens, _ = nearest(native_groups.ravel(), plate.reshape(-1, 3), palettes)
    fixed_rgb = palettes[native_groups, fixed_pens.reshape(144, 160)]

    payloads, rendered = [], []
    for frame in frames:
        current_attrs, current_colors, indices = fit_cel(
            frame, visible.ravel(), fixed_pens, attributes, palettes, seed_attributes)
        attrs[:, :20] = (attrs[:, :20] & 8) | current_attrs.reshape(18, 20)
        bank = bytearray(template)
        bank[TILES_SIZE:TILES_SIZE + ATTRS_SIZE] = attrs.tobytes()
        write_palettes(bank, current_colors)
        write_tiles(bank, indices)
        result = bytes(bank)
        groups, pens, rgb = decode(result)
        pixels = rgb[groups, pens].astype(np.uint8)
        if not np.array_equal(pixels[visible], fixed_rgb[visible]):
            raise ValueError("Encoded pixels disagree with the locked plate")
        payloads.append(np.frombuffer(result, np.uint8))
        rendered.append(pixels)
    return payloads, rendered


def follow_motion(previous, current, before, source):
    """Prefer consistent inks only where adjacent drawings actually agree.

    During a gradual reveal almost nothing stays fixed for the entire shot.
    Let the original map compete with both a fresh fit and a fit seeded by
    the preceding cel. Moving pixels always target the new drawing.
    """
    from encode import refine

    prior_data, prior_rgb = previous
    current_data, _ = current
    prior_rgb = prior_rgb.astype(np.int32)
    rgb = np.asarray(source, dtype=np.int32)
    still = (rgb == before).all(axis=2)
    target = rgb.copy()
    target[still] = np.rint((rgb[still] + prior_rgb[still]) / 2)

    def error(candidate):
        rendered = candidate[1].astype(np.int32)
        return ((rendered - rgb) ** 2).sum() + ((rendered[still] - prior_rgb[still]) ** 2).sum()

    choices = [current, refine(bytearray(current_data), target),
               refine(bytearray(prior_data), target)]
    return min(choices, key=error)


def fit_shots(payloads, frames, pictures, source_indices, shot_specs):
    """Stabilize configured contiguous master-cel ranges within the native edit."""
    payloads, frames = list(payloads), list(frames)
    if len({len(payloads), len(frames), len(pictures), len(source_indices)}) != 1:
        raise ValueError("Shot source and native frame counts differ")
    starts = np.asarray(source_indices)
    last_stop = 0
    shots = [(a, b, False) for a, b in shot_specs["source_cels"]]
    moving_shots = [(a, b, True) for a, b in shot_specs.get("moving_cels", [])]
    for start, stop, moving in merge(shots, moving_shots):
        if not 0 <= last_stop <= start < stop:
            raise ValueError("Expected ordered, nonoverlapping source cel ranges")
        selected = np.flatnonzero((starts >= start) & (starts < stop))
        if len(selected) < 2:
            raise ValueError("Palette-stable shot needs two or more selected cels")
        begin, end = int(selected[0]), int(selected[-1]) + 1
        if moving:
            for i in range(max(begin, 1), end):
                previous = payloads[i-1], frames[i-1]
                payloads[i], frames[i] = follow_motion(
                    previous, (payloads[i], frames[i]), pictures[i-1], pictures[i])
        else:
            template = bytes(payloads[selected[len(selected) // 2]])
            payloads[begin:end], frames[begin:end] = pack_shot(template, pictures[begin:end])
        last_stop = stop
    return payloads, frames
