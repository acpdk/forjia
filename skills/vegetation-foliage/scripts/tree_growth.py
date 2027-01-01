"""How the trees of grow_tree.py grow: year by year, competing for light. Imported, never run.

Method: Palubicki et al., "Self-organizing tree models for image synthesis", ACM Transactions on
Graphics 28(3), 2009 (light in a grid of cells, vigour shared by light, branches that die), with
the pipe model for thickness (Shinozaki et al., 1964). Same species and seed, same tree.
"""

from __future__ import annotations

import math
import random

CELL = 0.25          # m, side of a cell of the light grid
REACH = 7            # cells under a bud that its shade reaches
SIDE_BUD = 0.6       # light a side bud counts, against 1 of a tip
MAX_ORDER = 7        # a branch of a branch of a branch...
GOLDEN = 2.39996     # rad between one leaf and the next around a branch
LARGEST_TURN = 0.03  # rad that one piece of a branch bends under its weight
LOWEST_BRANCH = 0.15  # m above the ground under which no branch goes
LOWEST_TRUNK = 0.01  # m, the same for the trunk, whose first node may be a short step up

DEFAULTS = {
    "height": 12.0,       # m, where the tree stops growing
    "years": 60,          # most years it grows
    "step": 0.17,         # m between two nodes of a branch
    "vigour": 2.4,        # growth that one unit of light gives
    "longest": 4,         # most nodes a branch adds in a year
    "side_step": 1.0,     # length of the nodes of branches against those of the trunk
    "lead_young": 0.56,   # share of the vigour the main axis keeps: above 0.5 a pole, below a crown
    "lead_old": 0.46,     # the same when the tree is as tall as it gets
    "angle": 60.0,        # degrees between a branch and what it leaves
    "buds": 1,            # side buds of each node: 1 alternate leaves, 2 opposite leaves
    "whorl": 0,           # more side buds at the end of each year: conifers
    "trunk_buds": -1,     # the same on the trunk between two whorls: 0 leaves gaps, -1 as `buds`
    "uneven": 0.0,        # how much stronger some side branches are than others
    "flat": 0.0,          # 0 branches go everywhere, 1 they stay level: conifers
    "to_light": 0.3,      # how much a branch turns to the light
    "up": 0.45,           # how much the trunk turns up
    "up_side": 0.03,      # how much the branches turn up
    "wiggle": 0.1,        # how crooked branches are
    "shade": 0.2,         # shade that a metre of branch with its leaves gives
    "shade_fade": 2.0,    # the shade divides by this with each cell down
    "dies_below": 0.17,   # light for each node under which a branch dies
    "patience": 3,        # years a branch lives before it can die
    "bare_trunk": 0.0,    # m of trunk without branches
    "widest": 99.0,       # m from the trunk to the edge of the crown
    "twig": 0.0035,       # m, radius of the thinnest twigs
    "pipe": 2.3,          # exponent of the pipe model: lower gives a thicker trunk
    "sag": 0.1,           # how much branches bend under their weight
    "broken": 0.0,        # 0 whole, 1 a dead tree that has lost most of its branches
    "most_nodes": 150000,
}


def unit(x, y, z):
    size = math.sqrt(x * x + y * y + z * z)
    return (0.0, 1.0, 0.0) if size < 1e-9 else (x / size, y / size, z / size)


def turned(v, axis, angle):
    """`v` turned around the unit vector `axis`."""
    sin, cos = math.sin(angle), math.cos(angle)
    (x, y, z), (a, b, c) = v, axis
    along = (a * x + b * y + c * z) * (1 - cos)
    return (x * cos + (b * z - c * y) * sin + a * along,
            y * cos + (c * x - a * z) * sin + b * along,
            z * cos + (a * y - b * x) * sin + c * along)


def side_of(d):
    """A unit vector across `d`."""
    x, y, z = d
    return unit(0.0, z, -y) if abs(y) > 0.95 else unit(z, 0.0, -x)


class Light:
    """How much shade each cell of the air has."""

    def __init__(self, reach_m, height, rules):
        self.wide = 2 * (int(reach_m / CELL) + REACH + 2)
        self.tall = int(height / CELL) + 2 * REACH + 8
        self.shade = [0.0] * (self.wide * self.wide * self.tall)
        self.one = rules["shade"] / CELL
        self.layer = self.wide * self.wide
        self.cone = []
        for down in range(REACH + 1):
            weight = self.one * rules["shade_fade"] ** -down
            for x in range(-down, down + 1):
                for z in range(-down, down + 1):
                    if x * x + z * z <= down * down + 1:
                        self.cone.append((x + z * self.wide - down * self.layer, weight))
        # Where a branch looks for light: the 26 cells around, a cell and a half away.
        near = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)
                if x or y or z]
        self.ways = [unit(*way) for way in near]

    def cell(self, x, y, z):
        """The place of a point in `shade`, which always has room for the cone under it."""
        middle = self.wide // 2
        most = middle - REACH - 1
        a = max(-most, min(most, math.floor(x / CELL)))
        c = max(-most, min(most, math.floor(z / CELL)))
        b = max(0, min(self.tall - REACH - 2, math.floor(y / CELL)))
        return a + middle + (c + middle) * self.wide + (b + REACH + 1) * self.layer

    def cast(self, point, length):
        at, shade = self.cell(*point), self.shade
        for offset, weight in self.cone:
            shade[at + offset] += weight * length

    def at(self, x, y, z):
        """From 0, dark, to 1, open sky. A bud does not count its own shade."""
        light = 1.0 - (self.shade[self.cell(x, y, z)] - self.one * 0.25)
        return 1.0 if light > 1 else max(light, 0.0)

    def best_way(self, point, d):
        x, y, z = point
        a = b = c = 0.0
        reach = CELL * 1.5
        for i, j, k in self.ways:
            if i * d[0] + j * d[1] + k * d[2] >= 0:
                light = self.at(x + i * reach, y + j * reach, z + k * reach)
                a, b, c = a + i * light, b + j * light, c + k * light
        return unit(a, b, c)

    def around(self, point):
        """Shade of the nine cells of a level around `point`, for how dark a leaf looks."""
        at, wide = self.cell(*point), self.wide
        return sum(self.shade[at + a + b * wide] for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9


class Tree:
    """The nodes of every tree of a stand. A node always comes after the one it grows from."""

    def __init__(self):
        self.point, self.way, self.parent, self.main = [], [], [], []
        self.kids, self.buds, self.tip, self.order = [], [], [], []
        self.year, self.root, self.length, self.dead = [], [], [], []
        self.radius, self.shade, self.cut, self.luck = [], [], [], []

    def add(self, point, way, parent, order, year, root, length):
        self.point.append(point)
        self.way.append(way)
        self.parent.append(parent)
        self.order.append(order)
        self.year.append(year)
        self.length.append(length)
        self.main.append(-1)
        self.kids.append([])
        self.buds.append([])
        self.tip.append(False)
        self.dead.append(False)
        self.luck.append(1.0)
        self.root.append(root)
        return len(self.point) - 1


def grow(rules, spots, seed):
    """Grows one tree on each (x, z) of `spots`, all in the same light. Returns (tree, years)."""
    rng = random.Random(seed)
    far = max(math.hypot(x, z) for x, z in spots)
    light = Light(far + min(rules["height"], rules["widest"] + 2), rules["height"], rules)
    tree = Tree()
    for root, (x, z) in enumerate(spots):
        way = unit(rng.uniform(-0.05, 0.05), 1.0, rng.uniform(-0.05, 0.05))
        tree.add((x, 0.0, z), way, -1, 0, 0, root, 0.0)
        tree.tip[root] = True
    alive, tall, year = list(range(len(spots))), 0.0, 0
    while year < rules["years"] and tall < rules["height"] * 0.97:
        year += 1
        got, count = gather_light(tree, light, alive)
        alive = shed(tree, light, alive, (got, count), (rules, year, tall))
        share = min(1.0, tall / rules["height"])
        lead = rules["lead_young"] + (rules["lead_old"] - rules["lead_young"]) * share
        for shoot in share_vigour(tree, light, alive, got, (lead, rules["vigour"])):
            if len(tree.point) > rules["most_nodes"]:
                break
            tall = max(tall, extend(tree, light, shoot, (rules, spots, year), rng))
        alive.extend(range(alive[-1] + 1 if alive else 0, len(tree.point)))
        alive = sorted({i for i in alive if not tree.dead[i]})
        if len(tree.point) > rules["most_nodes"]:
            break
    finish(tree, light, rules, rng)
    return tree, year


def gather_light(tree, light, alive):
    """The light of all the buds after each node, and how many nodes come after it."""
    got, count = [0.0] * len(tree.point), [1] * len(tree.point)
    ahead, aside = CELL * 1.3, CELL * 1.2
    for i in reversed(alive):
        x, y, z = tree.point[i]
        if tree.tip[i]:
            a, b, c = tree.way[i]
            got[i] += light.at(x + a * ahead, y + b * ahead, z + c * ahead)
        for a, b, c in tree.buds[i]:
            got[i] += light.at(x + a * aside, y + b * aside, z + c * aside) * SIDE_BUD
        parent = tree.parent[i]
        if parent >= 0:
            got[parent] += got[i]
            count[parent] += count[i]
    return got, count


def shed(tree, light, alive, measured, now):
    """Branches that get less light than they cost die, and stop giving shade."""
    (got, count), (rules, year, tall) = measured, now
    bare = min(rules["bare_trunk"], tall * 0.4)
    left = []
    for i in alive:
        parent = tree.parent[i]
        dies = parent >= 0 and tree.dead[parent]
        if parent >= 0 and not dies and tree.main[parent] != i:
            is_old = year - tree.year[i] >= rules["patience"]
            is_dark = got[i] < rules["dies_below"] * count[i]
            is_low = tree.order[i] == 1 and tree.point[i][1] < bare
            dies = is_old and (is_dark or is_low)
            if dies:
                tree.kids[parent].remove(i)
        if dies:
            tree.dead[i] = True
            light.cast(tree.point[i], -tree.length[i])
        else:
            left.append(i)
    return left


def share_vigour(tree, light, alive, got, how):
    """Sends the vigour from the roots to the buds (Borchert and Honda). Returns new shoots."""
    lead, gain = how
    vigour = [0.0] * len(tree.point)
    shoots = []
    ahead, aside = CELL * 1.3, CELL * 1.2
    for i in alive:
        if tree.parent[i] < 0:
            vigour[i] = got[i] * gain
        x, y, z = tree.point[i]
        main, way = tree.main[i], tree.way[i]
        front = got[main] if main >= 0 else 0.0
        if main < 0 and tree.tip[i]:
            a, b, c = way
            front = light.at(x + a * ahead, y + b * ahead, z + c * ahead)
        sides = [(kid, None, got[kid]) for kid in tree.kids[i]]
        for bud in tree.buds[i]:
            a, b, c = bud
            lit = light.at(x + a * aside, y + b * aside, z + c * aside)
            sides.append((-1, bud, lit * SIDE_BUD))
        total = lead * front + (1 - lead) * sum(side[2] for side in sides)
        if total <= 0:
            continue
        part = vigour[i] / total
        if main >= 0:
            vigour[main] = part * lead * front
        elif tree.tip[i] and part * lead * front >= 1:
            shoots.append((i, way, part * lead * front, True))
        for kid, bud, lit in sides:
            given = part * (1 - lead) * lit
            if kid >= 0:
                vigour[kid] = given * tree.luck[kid]
            elif given >= 1 and tree.order[i] < MAX_ORDER:
                shoots.append((i, bud, given, False))
    return shoots


def extend(tree, light, shoot, now, rng):
    """Adds the nodes of one shoot. Returns how high it gets."""
    (at, way, vigour, is_tip), (rules, spots, year) = shoot, now
    whole = math.floor(vigour)
    count = min(whole, int(rules["longest"]))
    order = tree.order[at] + (not is_tip)
    if is_tip:
        tree.tip[at] = False
    else:
        tree.buds[at].remove(way)
    length = rules["step"] * min(vigour / whole, 1.6) * rng.uniform(0.85, 1.15)
    length *= rules["side_step"] if order else 1.0
    lift = rules["up_side"] if order else rules["up"]
    wiggle, pull = rules["wiggle"], rules["to_light"]
    is_flat, top = order > 0 and rules["flat"] > 0, 0.0
    root = tree.root[at]
    for k in range(count):
        x, y, z = tree.point[at]
        a, b, c = light.best_way((x, y, z), way)
        way = unit(way[0] + a * pull + rng.uniform(-wiggle, wiggle),
                   way[1] + b * pull + rng.uniform(-wiggle, wiggle) + lift,
                   way[2] + c * pull + rng.uniform(-wiggle, wiggle))
        if is_flat:
            way = unit(way[0], way[1] * (1 - rules["flat"] * 0.5), way[2])
        point = (x + way[0] * length, y + way[1] * length, z + way[2] * length)
        if not fits(point, spots[root], rules, LOWEST_BRANCH if order else LOWEST_TRUNK):
            tree.tip[at] = False
            break
        new = tree.add(point, way, at, order, year, root, length)
        light.cast(point, length)
        top = max(top, point[1])
        ends = k + 1 == count
        tree.tip[new] = ends
        few = rules["buds"] if order or rules["trunk_buds"] < 0 else rules["trunk_buds"]
        many = int(few) + (int(rules["whorl"]) if ends else 0)
        tree.buds[new] = new_buds(way, (new, k, many), is_flat and rules["flat"] > 0.5, rules, rng)
        if k == 0 and not is_tip:
            tree.kids[at].append(new)
            if order == 1 and rules["uneven"] > 0:
                tree.luck[new] = math.exp(rng.gauss(0, rules["uneven"]))
        else:
            tree.main[at] = new
        at = new
    return top


def new_buds(way, which, is_level, rules, rng):
    node, k, many = which
    side, buds = side_of(way), []
    for bud in range(many):
        around = node * GOLDEN + bud * math.tau / many
        if is_level:   # one to each side
            around = math.pi * ((bud + k) % 2)
        open_by = math.radians(rules["angle"]) * rng.uniform(0.8, 1.2)
        up = turned(side, way, math.pi / 2)
        buds.append(turned(turned(way, up, open_by), way, around + rng.uniform(-0.3, 0.3)))
    return buds


def fits(point, spot, rules, lowest):
    x, y, z = point
    if not lowest <= y <= rules["height"]:
        return False
    along = (y - rules["bare_trunk"]) / max(rules["height"] - rules["bare_trunk"], 0.1)
    edge = 0.35 + 0.65 * max(0.0, 1 - (along * 2 - 0.9) ** 2)
    return math.hypot(x - spot[0], z - spot[1]) <= rules["widest"] * edge


def finish(tree, light, rules, rng):
    """Bares the trunk, gives each node its thickness, breaks and bends."""
    bare = rules["bare_trunk"]
    parents = range(len(tree.point))
    for i in parents:
        parent = tree.parent[i]
        if parent < 0 or tree.dead[i] or bare <= 0:
            continue
        leaves_trunk = tree.order[i] == 1 and tree.main[parent] != i
        is_low = tree.order[i] > 0 and tree.point[i][1] < bare * 0.55
        if tree.dead[parent] or is_low or (leaves_trunk and tree.point[parent][1] < bare):
            tree.dead[i] = True
    thicken(tree, rules)
    tree.cut = [False] * len(tree.point)
    if rules["broken"] > 0:
        break_branches(tree, rules, rng)
    for i in parents:
        tree.kids[i] = [kid for kid in tree.kids[i] if not tree.dead[kid]]
        if tree.main[i] >= 0 and tree.dead[tree.main[i]]:
            tree.main[i] = -1
    tree.shade = [0.0 if tree.dead[i] else light.around(tree.point[i]) for i in parents]
    if rules["sag"] > 0:
        bend(tree, rules["sag"])


def thicken(tree, rules):
    power = rules["pipe"]
    carried = [0.0] * len(tree.point)
    tree.radius = [0.0] * len(tree.point)
    for i in range(len(tree.point) - 1, -1, -1):
        if tree.dead[i]:
            continue
        carried[i] = carried[i] or rules["twig"] ** power
        tree.radius[i] = carried[i] ** (1 / power)
        if tree.parent[i] >= 0:
            carried[tree.parent[i]] += carried[i]


def break_branches(tree, rules, rng):
    """The thinner, the sooner it is lost. Some thick ones leave a stump."""
    broken = rules["broken"]
    for i, parent in enumerate(tree.parent):
        if parent < 0 or tree.dead[i]:
            continue
        if tree.dead[parent]:
            tree.dead[i] = True
            continue
        radius, high = tree.radius[i], tree.point[i][1]
        chance = broken * min(0.02 / max(radius, 0.004), 1.2) * 0.25
        chance += 0.012 * broken if 0.02 < radius < 0.09 else 0.0
        may = high > 1 and (tree.order[i] > 0 or high > rules["height"] * 0.6)
        if may and rng.random() < chance:
            tree.dead[i] = tree.cut[parent] = True


def bend(tree, sag):
    """Turns each piece of a branch down by the weight it holds against how thick it is."""
    size = len(tree.point)
    weight, moment = [0.0] * size, [(0.0, 0.0)] * size
    old = list(tree.point)
    for i in range(size - 1, -1, -1):
        if tree.dead[i]:
            continue
        own = tree.radius[i] ** 2 * 1000 + 0.002
        weight[i] += own
        x, z = moment[i]
        moment[i] = (x + old[i][0] * own, z + old[i][2] * own)
        parent = tree.parent[i]
        if parent >= 0:
            weight[parent] += weight[i]
            a, b = moment[parent]
            moment[parent] = (a + moment[i][0], b + moment[i][1])
    turns = [((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))] * size
    for i, parent in enumerate(tree.parent):
        if parent < 0 or tree.dead[i]:
            continue
        frame, before = turns[parent], old[parent]
        x, z = moment[i][0] / weight[i] - before[0], moment[i][1] / weight[i] - before[2]
        lever = math.hypot(x, z)
        if lever > 0.01 and tree.order[i] > 0:
            angle = sag * 0.02 * weight[i] * lever / (tree.radius[i] * 10) ** 3
            axis = (z / lever, 0.0, -x / lever)
            frame = tuple(turned(v, axis, min(angle, LARGEST_TURN)) for v in frame)
        turns[i] = frame
        way = [now - then for now, then in zip(old[i], before, strict=True)]
        base = tree.point[parent]
        tree.point[i] = tuple(base[k] + sum(frame[j][k] * way[j] for j in range(3))
                              for k in range(3))
        tree.way[i] = tuple(sum(frame[j][k] * tree.way[i][j] for j in range(3)) for k in range(3))
