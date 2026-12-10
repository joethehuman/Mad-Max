"""Place DMA-ready picture data and uninterrupted raster streams into MBC5 banks."""

BANK = 0x4000
TILES = 360 * 16
ATTRIBUTES = 18 * 32
JOBS = 224  # four- and five-field DMA tables, padded for 16-byte GDMA alignment
PICTURE_SIZE = JOBS + TILES + ATTRIBUTES
PALETTE_RECORD_SIZE = 16 + 4640


def allocate(rom, used, picture_count, palette_count):
    # The linked areas start at $4000, and their lengths come from the same
    # linker symbols verified by check_cart. Never claim a byte of game data.
    ends = {bank: (used.get(bank, 0) + 255) & ~255 for bank in range(1, 512)}
    def locate(size):
        candidates = [bank for bank, pos in ends.items() if pos + size <= BANK]
        if not candidates:
            raise ValueError("V3 films exceed the remaining cartridge capacity")
        bank = max(candidates, key=ends.get)
        offset = ends[bank]
        ends[bank] = (offset + size + 255) & ~255
        if any(b != 0xFF for b in rom[bank * BANK + offset:bank * BANK + offset + size]):
            raise ValueError(f"Nonblank linker padding at {bank}:{offset + BANK:04x}")
        return bank, (BANK + offset) >> 8
    # Best-fit decreasing fills small existing holes before taking another bank.
    pictures = [locate(PICTURE_SIZE) for _ in range(picture_count)]
    palettes = [locate(PALETTE_RECORD_SIZE) for _ in range(palette_count)]
    return pictures, palettes


def placed_pointer(location):
    bank, page = location
    return bank.to_bytes(2, "little") + bytes([page])


def write_at(rom, location, data):
    bank, page = location
    address = bank * BANK + (page << 8) - BANK
    rom[address:address + len(data)] = data


def picture_record(page, image):
    # Two VBlank DMA jobs per field: tile patterns and a quarter of the
    # padded attribute map. Both hidden display pages get an absolute table.
    jobs = bytearray()
    base = (page << 8) + JOBS
    schedules = (
        # (VRAM bank, first tile within that bank, tile count, attribute blocks)
        # Carry four extra attribute blocks in the shorter second upload.
        # The flip field then has time for both APU events and the top-row palette.
        ((0, 0, 97, 9), (0, 97, 83, 13), (1, 0, 97, 9), (1, 97, 83, 5)),
        ((0, 0, 90, 4), (0, 90, 90, 4), (1, 0, 60, 9), (1, 60, 60, 9), (1, 120, 60, 10)),
    )
    for schedule in schedules:
        for back in (0, 1):
            attributes = 0
            for bank, tile, count, blocks in schedule:
                transfers = ((bank, (bank * 180 + tile) * 16, back * 0x0c00 + tile * 16, count),
                             (1, TILES + attributes, 0x1800 + back * 0x400 + attributes, blocks))
                for vbk, source, destination, size in transfers:
                    addr = base + source
                    jobs.extend((vbk, addr >> 8, addr & 255, destination >> 8, destination & 255, size - 1))
                attributes += blocks * 16
    return jobs.ljust(JOBS, b"\0") + image


def embed(rom, symbols, films):
    rom.extend(b"\xff" * (512 * BANK - len(rom)))
    used = {int(k[8:]): size for k, size in symbols.items() if k.startswith("l__CODE_") and k[8:].isdigit() and size}
    image_data = {}
    for _, payloads, _, _, _ in films:
        for payload in payloads:
            key = payload[:TILES + ATTRIBUTES]
            if key not in image_data:
                image_data[key] = len(image_data)
    total = sum(len(film[1]) for film in films)
    pictures, palettes = allocate(rom, used, len(image_data), total)
    for data, index in image_data.items():
        write_at(rom, pictures[index], picture_record(pictures[index][1], data))
    first = 0
    for scene, (name, payloads, ticks, fades, states) in enumerate(films):
        offsets = palettes[first:first + len(payloads)]
        tile_offsets = [pictures[image_data[data[:TILES + ATTRIBUTES]]] for data in payloads]
        for i, (data, loc) in enumerate(zip(payloads, offsets)):
            nxt = i + 1
            next_palette = offsets[nxt] if nxt < len(offsets) else (0, 0)
            next_tiles = tile_offsets[nxt] if nxt < len(offsets) else (0, 0)
            # Each flip toggles the background map, so source exposure parity
            # determines the destination page before the cartridge is built.
            stages = 5 if ticks[i] >= 5 else 4
            first_job = (96 if stages == 5 else 0) + ((i + 1) % 2) * 12 * stages
            last_job = first_job + 12 * stages if nxt < len(offsets) else first_job
            header = (placed_pointer(next_palette) + placed_pointer(next_tiles)
                      + bytes((ticks[i], fades[i], states[i], first_job, last_job)) + placed_pointer(tile_offsets[i]))
            write_at(rom, loc, header.ljust(16, b"\0") + data[0x1900:])
        for label, number, size in (("_story_catalog", offsets[0][0], 2),
                                    ("_story_pages", offsets[0][1], 1),
                                    ("_story_lengths", sum(ticks), 2)):
            index = symbols[label] + scene * size
            if index + size > BANK:
                raise ValueError(f"{label} outside fixed bank")
            rom[index:index + size] = number.to_bytes(size, "little")
        first += len(offsets)
    print(f"Placed {total} native exposures, {len(image_data)} distinct tile images; "
          f"{len({bank for bank, _ in pictures + palettes})} banks hold film data.")
