import copy

import pytest

from data.card.AAAregistry import create_card
from data.relic.AAAregistry import create_relic
from game.node.node_event_0 import EventChoice, EventState, preview_event_choice_hp_loss, lose_hp
from game.node.node_event_1_2 import build_knowing_skull_event
from game.run_state import RunState
from web.bridge import node_actions


@pytest.mark.parametrize('hp,uses,rod,expected', [
    (6, 0, False, True), (5, 0, False, True), (7, 0, False, False),
    (7, 1, False, True), (6, 0, True, False), (5, 0, True, True),
])
def test_skull_options_warn_at_actual_lethal_threshold(hp, uses, rod, expected):
    run = RunState('test:lethal', 'character.yoirine', hp=hp, max_hp=74)
    if rod:
        run.relics = [create_relic('relic.tungsten_rod')]
    run.pending_event = build_knowing_skull_event(run)
    run.pending_event.data['uses'] = uses
    before = copy.deepcopy(run)
    title, options = node_actions(run)
    assert title == '全知头骨'
    assert len(options) == 3
    assert all(option['lethal'] is expected for option in options)
    assert all(not option.get('disabled') for option in options)
    assert [option['command'] for option in options] == ['/card event 0', '/card event 1', '/card event 2']
    assert run == before  # 查看提示不扣血、不推进事件。


def test_skull_leave_cost_does_not_escalate_with_reward_cost():
    run = RunState('test', 'character.yoirine', hp=7, max_hp=74)
    run.pending_event = EventState('全知头骨', '', choices=[
        EventChoice('财富', 'skull_gold'), EventChoice('离开', 'skull_leave')], data={'uses': 3})
    assert [c['lethal'] for c in node_actions(run)[1]] == [True, False]


@pytest.mark.parametrize('effect,payload,data,raw', [
    ('shining_light_enter', {}, {}, 14),
    ('golden_idol_smash', {'percent': .25}, {}, 18),
    ('scrap_ooze_reach', {}, {'attempts': 4}, 7),
    ('cursed_tome_continue', {}, {'step': 2}, 3),
    ('sensory_stone_cards', {'hp_loss': 10}, {}, 10),
])
def test_other_event_costs_use_same_reduction_as_resolution(effect, payload, data, raw):
    run = RunState('test', 'character.yoirine', hp=raw-1, max_hp=74,
                   master_deck=[create_card('card.strike_yoirine')],
                   relics=[create_relic('relic.tungsten_rod')])
    choice = EventChoice('代价', effect, payload=payload)
    run.pending_event = EventState('事件', '', choices=[choice], data=data)
    assert preview_event_choice_hp_loss(run, run.pending_event, choice) == raw-1
    assert node_actions(run)[1][0]['lethal']
    lose_hp(run, raw)
    assert run.hp == 0


def test_safe_and_max_hp_options_are_not_marked_lethal():
    run = RunState('test', 'character.yoirine', hp=1, max_hp=74)
    run.pending_event = EventState('事件', '', choices=[
        EventChoice('离开', 'leave'), EventChoice('失去最大生命', 'winding_halls_find_way')])
    assert not any(c['lethal'] for c in node_actions(run)[1])
