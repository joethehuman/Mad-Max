"""Cut repeated bays at identical tile boundaries, keeping the masters intact."""
# (First omitted column in source pixels, span). Each bay repeats every 96px.
CUTS = {
    'Main Hall': ((208, 96), (704, 192)),
    'Classrooms': ((176, 192), (520, 96), (880, 96), (1152, 96)),
    'West Wing': ((288, 96), (512, 192), (992, 96), (1216, 96)),
}

def world_x(name, x):
    cuts = CUTS.get(name, ())
    assert not any(a <= x < a+span for a, span in cuts)
    return x-sum(span for a, span in cuts if x >= a+span)

def columns(name, width):
    return [x for x in range(0,width,8)
            if not any(a <= x < a+span for a,span in CUTS.get(name, ()))]

def landmarks():
    # The gameplay anchors travel with their painted doors and furniture.
    for name, marks in [
        ('Main Hall', dict(AV_DOOR=352, BENCH=460, CLASS_DOOR=947)),
        ('Classrooms', dict(DESK=684, ART_DOOR=1096, GYM_DOOR=1304)),
        ('West Wing', dict(CLUB_DOOR=124, TROPHIES=792, DANCE_DOOR=1496)),
    ]:
        for label, x in marks.items():
            yield label, world_x(name, x)
