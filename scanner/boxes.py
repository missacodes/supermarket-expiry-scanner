"""Boxes: [left, top, right, bottom], in dots."""


def width(b):
    return b[2] - b[0]


def height(b):
    return b[3] - b[1]


def area(b):
    return max(0, width(b)) * max(0, height(b))


def overlap(a, b):
    return area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def same(a, b):
    """How alike are two boxes? 1 = the same box, 0 = apart."""
    both = overlap(a, b)
    return both / max(1, area(a) + area(b) - both)


def inside(a, b):
    """How much of a is inside b? 1 = all of it."""
    return overlap(a, b) / max(1, area(a))


def middle(values):
    """The one in the middle, if they stood in order."""
    return sorted(values)[len(values) // 2]
