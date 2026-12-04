from copy import deepcopy

from app.game_service import GameService
from data.relic.AAAregistry import create_relic
from game.map_modes import MAP_RELIC, make_act, stack_options
from game.reward import get_available_relic_ids
from game.route import format_route_text, get_next_nodes
from game.run_engine import (choose_next_node, complete_current_node,
                             reset_current_node_from_snapshot, start_run)


def test_stack_moves_navigation_chest_and_snapshot():
    run, _ = start_run("map-test", seed=12, map_mode="stacks")
    run.clear_pending_nodes()
    assert MAP_RELIC in get_available_relic_ids(run)
    assert [len(stack) for stack in run.route_stacks] == [8] * 4
    assert len(stack_options(run)) == 3
    assert format_route_text(run).count("→") == 3
    original = deepcopy(run.route_stacks)
    run.relics.append(create_relic(MAP_RELIC))
    assert format_route_text(run).count("→") == 8
    assert run.route_stacks == original
    # Use identical rest rooms so each step exercises the actual node entry and exit.
    run.route_stacks[0] = ["rest"] * 8
    run.route_stacks[1] = ["rest"] * 8
    for _ in range(8):
        choose_next_node(run, 1)
        complete_current_node(run)
    assert run.stack_moves == 8
    assert [option[0] for option in stack_options(run)] == [2, 3, 4, 0]
    choose_next_node(run, 0)
    assert run.stack_moves == 9 and run.stack_chest_taken
    run, _ = reset_current_node_from_snapshot(run)
    assert run.stack_moves == 9 and run.stack_chest_taken
    complete_current_node(run)
    assert 0 not in [option[0] for option in stack_options(run)]
    for _ in range(6):
        choose_next_node(run, 2)
        assert run.get_current_node().node_type == "rest"
        complete_current_node(run)
    assert run.stack_moves == 15 and run.get_current_node().node_type == "boss"
    assert run.current_battle
    run.current_battle = None
    complete_current_node(run)
    assert run.current_node_id == "act2.floor00"
    assert run.stack_moves == 0 and not run.stack_chest_taken
    assert len(stack_options(run)) == 4


def test_web_paths_and_qq_mode_gate():
    qq = GameService()
    assert "可选地图" in qq.handle_message("qq", "u", "/card new 0 paths")
    qq.handle_message("qq", "u", "/card new 0 stacks")
    assert qq.get_run("qq").map_mode == "stacks"
    web = GameService(web_maps=True)
    web.handle_message("web", "u", "/card new 0 paths")
    run = web.get_run("web")
    assert run.map_mode == "paths" and MAP_RELIC not in get_available_relic_ids(run)
    assert make_act(run, 1, None, 18) == make_act(run, 1, None, 18)
    nodes = run.route_nodes
    reachable = {nodes[0].node_id}
    for node in sorted(nodes, key=lambda item: item.floor):
        assert node.node_id in reachable
        children = get_next_nodes(nodes, node)
        assert children or node.node_type == "boss"
        assert all(child.floor == node.floor + 1 for child in children)
        reachable.update(child.node_id for child in children)
