"""World coordinates on the three playable, uncut school panoramas."""
LANDMARKS = {
    'hall': dict(AV_DOOR=256, BENCH=364, CLASS_DOOR=659),
    'class': dict(DESK=396, ART_DOOR=712, GYM_DOOR=824),
    'west': dict(CLUB_DOOR=124, TROPHIES=504, DANCE_DOOR=1016),
}


def landmarks():
    for room in LANDMARKS.values():
        yield from room.items()
