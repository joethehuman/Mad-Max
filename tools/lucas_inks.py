"""Keep Lucas's hairline distinct from the dark hospital window on the LCD."""
import numpy as np

PLUM = (56,43,61)
NIGHT = (24,32,48)
WINDOW = (PLUM, NIGHT, (40,56,74), (65,89,112), (97,138,147))


def crown_indices(tile, palette):
    # The silhouette and the cool window fit in one four-ink tile. A plain
    # least-squares fit otherwise collapses both to the same middle shade.
    matched=(tile[:,None,:]==WINDOW).all(axis=2)
    if not matched[:,0].any() or not matched.any(axis=1).all():
        return None
    colors=tile.copy()
    colors[matched[:,0]]=NIGHT
    exact=(colors[:,None,:]==palette).all(axis=2)
    if not exact.any(axis=1).all():
        raise ValueError("The crown and window require their four registered cool inks")
    return exact.argmax(axis=1)
