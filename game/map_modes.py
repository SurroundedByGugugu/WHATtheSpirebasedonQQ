"""Alternate routes for the first three acts of a single-player run."""
import random

from data.route.route_templates import NODE_NAME_BY_TYPE
from game.route import RouteNode, build_route, get_node_act


MODE_NAMES = {"grid": "五线地图", "paths": "随机多线路", "stacks": "蠕行的恐惧"}
MAP_RELIC = "relic.navigation_map"
MOVE_LIMIT = 15
STACK_SIZE = 8
ROOMS = ("normal_enemy", "elite", "mystery", "shop", "rest", "treasure")
WEIGHTS = (40, 12, 24, 8, 12, 4)


def make_act(run, act, generator, seed):
    if act >= 4 or run.map_mode == "grid":
        return build_route(generator(seed=seed))
    rng = random.Random(seed)
    prefix = f"act{act}."
    entry = RouteNode(prefix + "floor00", "ancient", NODE_NAME_BY_TYPE["ancient"], floor=0)
    boss = RouteNode(prefix + "boss", "boss", "Boss", floor=16, col=2)
    if run.map_mode == "stacks":
        run.stack_moves = 0
        run.stack_chest_taken = False
        run.route_stacks = [rng.choices(ROOMS, weights=WEIGHTS, k=STACK_SIZE) for _ in range(4)]
        return [entry, boss]

    # Each walk adds edges to the shared graph. Merging walks creates forks.
    nodes = {}
    starts = rng.sample(range(5), 3)
    for start in starts * 2:
        previous = entry
        col = start
        for floor in range(1, 16):
            key = (floor, col)
            if key not in nodes:
                kind = {1: "starting", 9: "treasure", 15: "rest"}.get(floor)
                if kind is None:
                    kind = rng.choices(ROOMS, weights=WEIGHTS)[0]
                nodes[key] = RouteNode(f"{prefix}floor{floor:02}.col{col}", kind,
                                       NODE_NAME_BY_TYPE[kind], floor=floor, col=col)
            node = nodes[key]
            if node.node_id not in previous.next_node_ids:
                previous.next_node_ids.append(node.node_id)
            previous = node
            col = rng.randint(max(0, col - 1), min(4, col + 1))
        if boss.node_id not in previous.next_node_ids:
            previous.next_node_ids.append(boss.node_id)
    return [entry, *nodes.values(), boss]


def uses_stacks(run):
    return run.map_mode == "stacks" and get_node_act(run.get_current_node()) < 4


def stack_options(run):
    """Command number, label and room type. Zero is reserved for the bonus chest."""
    if run.stack_moves >= MOVE_LIMIT:
        return [(0, "进入 Boss", "boss")]
    navigation = int(any(r.relic_id == MAP_RELIC for r in run.relics))
    options = []
    for lane, stack in enumerate(run.route_stacks[:3 + navigation], 1):
        if stack:
            visible = [NODE_NAME_BY_TYPE[k] for k in stack[:2 + navigation]]
            label = f"岔路{lane}：{visible[0]}"
            if visible[1:]:
                label += "（→ " + " → ".join(visible[1:]) + "）"
            options.append((lane, label, stack[0]))
    if run.stack_moves >= 8 and not run.stack_chest_taken:
        options.append((0, "宝箱岔路：固定宝箱", "treasure"))
    return options


def stack_route_text(run):
    lines = [f"本幕移动 {run.stack_moves}/{MOVE_LIMIT}"]
    if run.get_current_node().node_type != "boss":
        lines.extend(f"{label}  /card next {lane}" for lane, label, _ in stack_options(run))
    return "\n".join(lines)


def take_stack(run, lane):
    kind = next((kind for number, _, kind in stack_options(run) if lane == number), None)
    if kind is None:
        return None
    act = get_node_act(run.get_current_node())
    if kind == "boss":
        return f"act{act}.boss"
    if lane == 0:
        run.stack_chest_taken = True
    else:
        run.route_stacks[lane - 1].pop(0)
    run.stack_moves += 1
    node = RouteNode(f"act{act}.floor{run.stack_moves:02}.lane{lane}", kind,
                     NODE_NAME_BY_TYPE[kind], floor=run.stack_moves, col=lane)
    run.route_nodes.append(node)
    return node.node_id
