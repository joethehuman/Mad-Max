"""Pack the seven native films into the free space of a linked 4 MiB MBC5 image."""
from collections import Counter
from dataclasses import dataclass
from typing import NamedTuple

BANK = 0x4000
CAPACITY = 256 * BANK
TILE = 16
COLOR_ROW = 32
PICTURE = 6336
PALETTE = 0x1900
PLANES = ((0, 2880, 0), (2880, 5760, 1), (5760, PICTURE, 1))

# Double-speed CGB machine cycles. Allow for every DMA setup, even when two
# adjacent transfers share a source bank. This is the whole field’s tile
# budget. divide_group moves part of it ahead of the VBlank page flip.
SETUP_CYCLES = 48
BLOCK_CYCLES = 16
# Reserve a further scanline and change for the four-voice score, input
# polling at holds and the first row of a newly lit page. Merge short
# runs at authoring time so the cap costs ROM, never extra display fields.
FIELD_BUDGET = 1760
MAX_BLOCKS = 128


class Transfer(NamedTuple):
    vram_bank: int
    destination: int
    bank: int
    source: int
    count: int


@dataclass
class Frame:
    image: bytes
    runs: list
    colors: list
    available_fields: int
    duration: int
    fade: int
    caption: int


def pointer(location):
    bank, address = location
    return bytes((bank, address & 255, address >> 8))


class Cartridge:
    def __init__(self, rom, symbols):
        if len(rom) != CAPACITY:
            raise ValueError("Expected the linked 4 MiB MBC5 image")
        self.rom = rom
        self.ends = [BANK] + [symbols.get(f"l__CODE_{bank}", 0) for bank in range(1, 256)]

    def write(self, bank, start, data):
        end = start + len(data)
        if not 0 < bank < 256 or not self.ends[bank] <= start <= end <= BANK:
            raise ValueError(f"Invalid film allocation at bank {bank}:{BANK+start:04x}")
        offset = bank * BANK + start
        if self.rom[offset:offset + len(data)] != b"\xff" * len(data):
            raise ValueError(f"Film data overlaps linked ROM at {bank}:{BANK+start:04x}")
        self.rom[offset:offset + len(data)] = data
        self.ends[bank] = end
        return bank, BANK + start

    def put(self, data, alignment=1):
        # Best fit preserves the larger remaining holes for later records.
        fits = []
        for bank, end in enumerate(self.ends[1:], 1):
            start = (end + alignment - 1) & -alignment
            if start + len(data) <= BANK:
                fits.append((end, -bank, start))
        if not fits:
            raise ValueError(f"4 MiB cartridge has no room for a {len(data)}-byte record")
        _, negative_bank, start = max(fits)
        return self.write(-negative_bank, start, data)

    def catalog(self, address, data):
        if address < 0 or address + len(data) > BANK:
            raise ValueError("Film catalog must be in ROM0")
        self.rom[address:address + len(data)] = data


def atlas(cart, tracks, size):
    """Keep often-consecutive blocks adjacent so one DMA or raster span covers them."""
    ids = {}
    weights = Counter()
    for track in tracks:
        sequence = [ids.setdefault(block, len(ids)) for block in track]
        weights.update(zip(sequence, sequence[1:]))

    # A block has at most one physical neighbour on each side. Join the most
    # frequently read pairs first, excluding edges that would close a cycle.
    parent = list(range(len(ids)))
    successor = {}
    predecessors = set()

    def root(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for (left, right), _ in weights.most_common():
        if left in successor or right in predecessors:
            continue
        first, second = root(left), root(right)
        if first != second:
            successor[left] = right
            predecessors.add(right)
            parent[second] = first

    source = list(ids)
    ordered = []
    for index in range(len(source)):
        if index in predecessors:
            continue
        while True:
            ordered.append(source[index])
            if index not in successor:
                break
            index = successor[index]
    assert len(ordered) == len(source)

    addresses = {}
    index = 0
    for bank in sorted(range(1, 256), key=lambda b: cart.ends[b], reverse=True):
        start = (cart.ends[bank] + size - 1) & -size
        count = min((BANK - start) // size, len(ordered) - index)
        if not count:
            continue
        assigned = ordered[index:index + count]
        cart.write(bank, start, b"".join(assigned))
        for j, block in enumerate(assigned):
            addresses[block] = bank, BANK + start + size*j
        index += count
        if index == len(ordered):
            break
    if index != len(ordered):
        raise ValueError("Native film atlas exceeds the cartridge")
    return addresses


def changed_runs(image, previous, page):
    runs = []
    for plane, (start, end, vram_bank) in enumerate(PLANES):
        base = page * 0xc00 if plane < 2 else 0x1800 + page * 0x400
        run = []
        for offset in range(start, end, TILE):
            tile = image[offset:offset + TILE]
            if previous is None or tile != previous[offset:offset + TILE]:
                if not run:
                    destination = base + offset - start
                run.append(tile)
            elif run:
                runs.append((vram_bank, destination, run))
                run = []
        if run:
            runs.append((vram_bank, destination, run))
    return runs


def spans(blocks, addresses, size, limit):
    result = []
    for block in blocks:
        bank, address = addresses[block]
        if result:
            last_bank, first, count = result[-1]
            if bank == last_bank and address == first + size*count and count < limit:
                result[-1][2] += 1
                continue
        result.append([bank, address, 1])
    return result


def schedule(jobs):
    """Prepare the hidden page in order, with a fixed work budget per refresh."""
    groups = []
    room = 0
    for vram_bank, dst, bank, src, count in jobs:
        while count:
            if room < SETUP_CYCLES + BLOCK_CYCLES:
                groups.append([])
                room = FIELD_BUDGET
            take = min(count, (room - SETUP_CYCLES) // BLOCK_CYCLES)
            groups[-1].append(Transfer(vram_bank, dst, bank, src, take))
            room -= SETUP_CYCLES + BLOCK_CYCLES * take
            count -= take
            src += take * TILE
            dst += take * TILE
    return groups


def fit_transfers(frame, tiles, cart, copies):
    jobs = []
    for vram_bank, dst, run in frame.runs:
        for bank, src, count in spans(run, tiles, TILE, MAX_BLOCKS):
            jobs.append(Transfer(vram_bank, dst, bank, src, count))
            dst += TILE * count

    # A fast cut sometimes needs fewer bank changes. Duplicate the cheapest
    # neighbouring strips until the next picture fits its authored deadline.
    while len(schedule(jobs)) > frame.available_fields:
        best = None
        for i, (left, right) in enumerate(zip(jobs, jobs[1:])):
            gap = right.destination - left.destination - left.count*TILE
            if left.vram_bank != right.vram_bank or gap not in (0, TILE, 2*TILE):
                continue
            size = right.destination - left.destination + right.count*TILE
            if size <= MAX_BLOCKS*TILE:
                saved = SETUP_CYCLES - (gap // TILE)*BLOCK_CYCLES
                candidate = (size / saved, i, size)
                if best is None or candidate < best:
                    best = candidate
        if best is None:
            raise ValueError(f"Image cannot upload in {frame.available_fields} fields")
        _, i, size = best
        left = jobs[i]
        dst = left.destination
        if dst >= 0x1800:
            offset = 5760 + (dst & 0x3ff)
        else:
            offset = (2880 if left.vram_bank else 0) + dst % 0xc00
        # Defer placement until merging is complete. Intermediate copies need
        # no storage. A negative bank here identifies an offset in this cel.
        jobs[i:i + 2] = [Transfer(left.vram_bank, dst, -1, offset, size // TILE)]

    ready = []
    for job in jobs:
        if job.bank < 0:
            data = frame.image[job.source:job.source + TILE*job.count]
            if data not in copies:
                copies[data] = cart.put(data, TILE)
            bank, address = copies[data]
            job = job._replace(bank=bank, source=address)
        ready.append(job)
    return schedule(ready)


# The first scanline only updates colors. Two setup lines per strip and three
# lines per tile use at most 141 lines, leaving the bottom for the film clock.
EARLY_TILES = 40
EARLY_STRIPS = 10


def divide_group(group):
    """Move long hidden-page strips into the visible part of the preceding field."""
    early = []
    slow = []
    room = EARLY_TILES
    for job in sorted(group, key=lambda j: -j.count):
        if room and len(early) < EARLY_STRIPS:
            take = min(room, job.count)
            early.append(job._replace(count=take))
            room -= take
            if take == job.count:
                continue
            job = job._replace(destination=job.destination + take * TILE,
                               source=job.source + take * TILE, count=job.count - take)
        slow.append(job)
    return early, slow


def pack_plan(groups, warmup):
    data = bytearray([len(groups)])
    for group in groups:
        early, slow = ([], group) if warmup else divide_group(group)
        data.extend((len(early), len(slow)))
        for vram_bank, dst, bank, src, count in [*early, *slow]:
            low = (src & 0xf0) | ((dst >> 4) & 15)
            data.extend((bank, src >> 8, low, (dst >> 8) | (vram_bank << 7), count - 1))
    return data


def embed(rom, symbols, films):
    cart = Cartridge(rom, symbols)
    scenes = []
    for _, payloads, ticks, fades, states in films:
        scene = []
        for i, payload in enumerate(payloads):
            image = payload[:PICTURE]
            # The two VRAM pages alternate. A hidden page still contains the
            # image shown two cels ago. Initialize both pages in every film.
            prior = payloads[i-2][:PICTURE] if i >= 2 else None
            runs = changed_runs(image, prior, i & 1)
            palette = payload[PALETTE:]
            rows = [palette[n:n + COLOR_ROW] for n in range(0, len(palette), COLOR_ROW)]
            scene.append(Frame(image, runs, rows, ticks[i-1] if i else 4, ticks[i], fades[i], states[i]))
        scenes.append(scene)

    tile_runs = (run for scene in scenes for frame in scene for _, _, run in frame.runs)
    tiles = atlas(cart, tile_runs, TILE)
    colors = atlas(cart, (frame.colors[2:] for scene in scenes for frame in scene), COLOR_ROW)
    seeds = {}
    for scene in scenes:
        for frame in scene:
            top = b"".join(frame.colors[:2])
            if top not in seeds:
                seeds[top] = cart.put(top)
    peak = 0
    copies = {}
    for number, scene in enumerate(scenes):
        next_frame = next_plan = (0, 0)
        for frame in reversed(scene):
            groups = fit_transfers(frame, tiles, cart, copies)
            for group in groups:
                peak = max(peak, sum(SETUP_CYCLES + BLOCK_CYCLES*j.count for j in group))
            plan = cart.put(pack_plan(groups, warmup=frame is scene[0]))
            program = bytearray()
            for bank, addr, count in spans(frame.colors[2:], colors, COLOR_ROW, 32):
                program.extend((bank, addr >> 8, (addr & 0xe0) | (count - 1)))
            header = (pointer(next_frame) + bytes((frame.duration, frame.fade, frame.caption))
                      + pointer(next_plan) + pointer(plan) + pointer(seeds[b"".join(frame.colors[:2])]))
            next_frame = cart.put(header + program)
            next_plan = plan
        bank, address = next_frame
        cart.catalog(symbols["_story_catalog"] + number, bytes([bank]))
        cart.catalog(symbols["_story_addresses"] + 2*number, address.to_bytes(2, "little"))
        ticks = sum(frame.duration for frame in scene)
        cart.catalog(symbols["_story_lengths"] + 2*number, ticks.to_bytes(2, "little"))

    free = CAPACITY - sum(cart.ends)
    print(f"Packed {sum(map(len, scenes))} lossless film cels, {len(tiles)} distinct tiles and "
          f"{len(colors)} scanline blocks; {free} bytes free, peak DMA field {peak} machine cycles.")
