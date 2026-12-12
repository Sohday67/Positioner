"""Plan a single restore without modifying the user's saved snapshot."""


def point(icon):
    return icon["x"], icon["y"]


def plan_restore(saved, current, additions):
    """Return moves and the positions to remember for newer icons.

    Saved icons have priority. If Explorer puts a new icon on a protected
    square, follow the chain of displaced icons to a square being vacated.
    This works across monitors without guessing grid size or DPI.
    """
    actual = {key: point(icon) for key, icon in current.items()}
    if len(set(actual.values())) != len(actual):
        raise ValueError("Desktop positions are not yet distinct")

    target = {k: point(saved[k]) for k in actual if k in saved}
    reserved = set(target.values())
    if not target or len(reserved) != len(target):
        raise ValueError("No common icons or overlapping saved positions")

    for k in actual:
        if k not in target and k in additions:
            xy = tuple(additions[k])
            if xy not in reserved:
                target[k] = xy
                reserved.add(xy)

    # Preserve every unoccupied position before resolving collisions.
    for k, xy in actual.items():
        if k not in target and xy not in reserved:
            target[k] = xy
            reserved.add(xy)
    vacated = {xy: actual[k] for k, xy in target.items()}
    for k, xy in actual.items():
        if k not in target:
            # Both input and targets are unique, so a chain starting at an
            # unassigned icon cannot lead into a cycle.
            while xy in vacated:
                xy = vacated[xy]
            target[k] = xy

    changes = {k: {"x": x, "y": y} for k, (x, y) in target.items()
               if actual[k] != (x, y)}
    extra = {k: list(xy) for k, xy in target.items() if k not in saved}
    return changes, extra


class RestoreBudget:
    """Bound writes when the shell cannot keep a requested layout."""
    def __init__(self):
        self.attempts = []

    def allow(self, now):
        self.attempts = [t for t in self.attempts if now - t < 30]
        if len(self.attempts) >= 3:
            return False
        self.attempts.append(now)
        return True
