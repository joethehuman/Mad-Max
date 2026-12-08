"""CGB lighting and the shared inks used by the Snow Ball master."""


def ramp(*values):
    return tuple(tuple(bytes.fromhex(value)) for value in values)


# Keep fixture colors in separate hardware palettes so the three circuits can
# die without changing a single tile or taking the rim light off the actors.
BACKGROUND = (
    ramp('151426','272743','3d4261','656b89'),
    ramp('211a31','333650','515d7e','a7bad2'),
    ramp('513742','725043','a5745f','d1a17a'),
    ramp('191827','342638','665169','ad7476'),
    ramp('292741','3b3955','b36b58','ffd294'),
    ramp('292741','3b3955','b36b58','ffd294'),
    ramp('292741','3b3955','b36b58','ffd294'),
    ramp('201528','4f273e','a34e63','ed9c85'),
)
DARK = (
    ramp('100d1e','19162c','2a2441','474567'),
    ramp('120e20','20192f','352a49','6c5d7c'),
    ramp('1e1423','372139','552e49','7e5060'),
    ramp('150f20','27172a','4d2c45','6f4459'),
    ramp('181327','202039','36253e','4c334a'),
    ramp('181327','202039','36253e','4c334a'),
    ramp('181327','202039','36253e','4c334a'),
    ramp('180e20','3c1b35','74334f','b66a71'),
)
TITLE = ramp('120e20','502b49','dc8c79','ffe2ba')
OBJECTS = {
    'Max': ramp('22182a','647d9c','34435f','f3b88c','bc5c4a'),
    'Vecna': ramp('241124','67324c','a75267','dc978b'),
    'Eleven': ramp('182135','487f91','9ed2c4','edbfa6'),
}
OBJECT_PALETTES = (
    ('Max',(0,1,2)), ('Max',(0,4,3)), ('Max',(0,1,3)),
    ('Vecna',(0,1,2)), ('Vecna',(0,2,3)),
    ('Eleven',(0,1,2)), ('Eleven',(0,1,3)),
)


def gym_palette(x,y):
    # Each boundary is also a hardware tile boundary.
    if 120<=x<144 and 48<=y<80:
        return 7
    if 24<=y<48:
        return 4+x//56
    if 80<=y:
        return 3 if ((x<40 and y>=96) or (x>=136 and y>=120)) else 2
    return int(y>=48)


def lighting(stage):
    colors=[]
    for index,(bright,dark) in enumerate(zip(BACKGROUND,DARK)):
        if 4<=index<=6:
            colors.append(dark if index>=7-stage else bright)
        else:
            colors.append(tuple(tuple((b*(3-stage)+d*stage+1)//3 for b,d in zip(a,z))
                                for a,z in zip(bright,dark)))
    return tuple(colors)


LIGHTING=tuple(lighting(i) for i in range(4))
