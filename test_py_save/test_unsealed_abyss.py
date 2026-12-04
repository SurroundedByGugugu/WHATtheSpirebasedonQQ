import copy

import pytest

from data.card.AAAregistry import create_card
from data.relic.yoirine_relic import UnsealedAbyssRelic
from game.constants import KEYWORD_INNATE, KEYWORD_RETAIN, KEYWORD_EXHAUST
from game.engine import play_card
from game.run_state import RunState
from game.unsealed_abyss import choose, special_domain, DOMAIN_IDS, SPECIAL
from test_py_save.test_abyss_combat_regressions import make_battle


@pytest.mark.parametrize('ids', [[], ['card.strike_yoirine'], [DOMAIN_IDS[0]], [DOMAIN_IDS[1]], list(DOMAIN_IDS), list(DOMAIN_IDS) * 2])
@pytest.mark.parametrize('choice', [0, 1])
def test_domain_choice_replaces_one_or_adds_and_can_keep_rest(ids, choice):
    run = RunState('test', 'character.yoirine', master_deck=[create_card(cid) for cid in ids])
    old = list(run.master_deck)
    UnsealedAbyssRelic().on_obtained(run)
    target = run.pending_unsealed_abyss['target']
    choose(run, str(choice))
    empowered = next(c for c in run.master_deck if c.card_vars.get(SPECIAL))
    assert empowered.card_id == DOMAIN_IDS[choice] and empowered.upgraded
    assert empowered.cost == 1
    assert {KEYWORD_INNATE, KEYWORD_RETAIN, KEYWORD_EXHAUST} <= set(empowered.keywords)
    assert len(run.master_deck) == len(old) + int(target is None)
    assert all(c is run.master_deck[i] for i, c in enumerate(old) if i != target)
    if run.pending_unsealed_abyss:
        choose(run, 'skip')
    assert run.pending_unsealed_abyss is None


def test_initial_crystal_priority_and_optional_multiple_removals():
    run = RunState('test', 'character.yoirine', master_deck=[create_card(cid) for cid in
                   [DOMAIN_IDS[0], DOMAIN_IDS[1], DOMAIN_IDS[0], 'card.strike_yoirine']])
    run.master_deck[2].card_vars['starting_crystal_zone'] = 1
    UnsealedAbyssRelic().on_obtained(run)
    assert run.pending_unsealed_abyss['target'] == 2
    choose(run, '1')
    protected = run.master_deck[2]
    choose(run, '0')
    choose(run, '0')
    assert run.master_deck[0] is protected
    assert len(run.master_deck) == 2
    assert run.pending_unsealed_abyss is None


def play(state, card):
    state.player.hand.insert(0, card)
    state.player.cost = 10
    return play_card(state, 0)


@pytest.mark.parametrize('domain_id', DOMAIN_IDS)
@pytest.mark.parametrize('clear_zone_first', [False, True])
def test_dissipation_loop_preserves_hand_limit_and_recovers_all_domains(domain_id, clear_zone_first):
    state = make_battle()
    state.player.relics = [UnsealedAbyssRelic()]
    domain = special_domain(domain_id)
    initial_limit = state.player.max_hand_size
    play(state, domain)
    assert state.active_zone.is_extreme
    assert domain in state.player.exhaust_pile
    assert state.player.max_hand_size == initial_limit + 1
    dissipation = state.player.hand.pop()
    assert dissipation.card_id == 'card.dissipating_condensation'
    assert dissipation.cost == 0 and dissipation.quantity == 'event'
    assert not dissipation.attack_element and not dissipation.attack_type
    assert {KEYWORD_RETAIN, KEYWORD_EXHAUST} <= set(dissipation.keywords)
    others = [create_card(cid) for cid in (*DOMAIN_IDS, 'card.fire_zone')]
    unrelated = create_card('card.lightless_prayer')
    state.player.exhaust_pile.extend(others + [unrelated])
    if clear_zone_first:
        state.active_zone = None
    play(state, dissipation)
    assert state.active_zone is None
    assert state.player.max_hand_size == initial_limit + 1
    assert state.player.exhaust_pile == [unrelated, dissipation]
    assert state.player.draw_pile == [domain] + others
    state.player.draw_pile.remove(domain)
    play(state, domain)
    assert state.player.hand == [dissipation]
    assert state.player.max_hand_size == initial_limit + 1
    assert dissipation not in state.player.exhaust_pile
    # 再次打出且逸散尚在手牌时，不重复生成或增加上限。
    state.player.exhaust_pile.remove(domain)
    play(state, domain)
    assert state.player.hand == [dissipation]
    assert state.player.max_hand_size == initial_limit + 1
    fresh = make_battle()
    fresh.player.relics = [UnsealedAbyssRelic()]
    play(fresh, copy.deepcopy(domain))
    assert fresh.player.max_hand_size == initial_limit + 1
    assert len(fresh.player.hand) == 1


def test_ordinary_domain_does_not_grant_dissipation():
    state = make_battle()
    state.player.relics = [UnsealedAbyssRelic()]
    limit = state.player.max_hand_size
    play(state, create_card(DOMAIN_IDS[0]))
    assert not state.player.hand
    assert state.player.max_hand_size == limit


def test_browser_options_and_chat_commands_complete_selection():
    from app.game_service import GameService
    from web.bridge import run_selection
    from game.run_engine import choose_next_node

    service = GameService()
    service.handle_message('test:abyss', 'tester', '/card new 3')
    run = service.get_run('test:abyss')
    initial = next(c for c in run.master_deck if c.card_id == DOMAIN_IDS[0])
    assert initial.card_vars['starting_crystal_zone'] == 1
    run.master_deck.append(create_card(DOMAIN_IDS[1]))
    UnsealedAbyssRelic().on_obtained(run)
    assert '解封的深渊' in choose_next_node(run, 0)
    command = run_selection(run)['options'][1]['command']
    reply = service.handle_message('test:abyss', 'tester', command)
    assert '刻阴领域+' in reply
    assert run.pending_unsealed_abyss['stage'] == 'remove'
    command = run_selection(run)['options'][-1]['command']
    service.handle_message('test:abyss', 'tester', command)
    assert run.pending_unsealed_abyss is None
    assert len([c for c in run.master_deck if c.card_id == DOMAIN_IDS[1]]) == 2
