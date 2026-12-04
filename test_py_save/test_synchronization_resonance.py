import pytest

from data.card.AAAregistry import create_card
from data.card.upgrade_rules import upgrade_card
from data.zones.element_zones import ElementZone
from game.constants import KEYWORD_EXHAUST, KEYWORD_RESONANCE
from game.engine import choose_pending_synchronization_card, play_card
from test_py_save.test_abyss_combat_regressions import make_battle


def synchronize(state, target, upgraded, pile_name='draw_pile'):
    sync = create_card('card.synchronization')
    if upgraded:
        sync = upgrade_card(sync)
    state.player.hand = [sync]
    getattr(state.player, pile_name).append(target)
    play_card(state, 0)
    choose_pending_synchronization_card(state, 0)
    assert KEYWORD_RESONANCE in target.keywords
    assert sync in state.player.exhaust_pile


@pytest.mark.parametrize('upgraded', [False, True])
@pytest.mark.parametrize('element', ['crystal', 'shade'])
@pytest.mark.parametrize('pile_name', ['hand', 'draw_pile', 'discard_pile'])
def test_resonance_uses_synchronized_cards_own_exhaust_keyword(upgraded, element, pile_name):
    state = make_battle()
    target = create_card('card.strike_yoirine')
    synchronize(state, target, upgraded, pile_name)
    assert (KEYWORD_EXHAUST in target.keywords) is (not upgraded)
    getattr(state.player, pile_name).remove(target)
    state.player.draw_pile = [target]
    state.active_zone = ElementZone(element)
    hp_before = state.enemies[0].hp
    logs = state.player.draw_cards(1, game_state=state)
    assert state.enemies[0].hp < hp_before
    assert target not in state.player.hand
    assert (target in state.player.exhaust_pile) is (not upgraded)
    assert (target in state.player.discard_pile) is upgraded
    assert '并在结算后消耗' not in '\n'.join(logs)
    if upgraded:
        # 洗回抽牌堆后，共鸣应能再次触发。
        state.player.discard_pile.remove(target)
        state.player.draw_pile = [target]
        hp_before = state.enemies[0].hp
        state.player.draw_cards(1, game_state=state)
        assert state.enemies[0].hp < hp_before
        assert target in state.player.discard_pile
        assert target not in state.player.exhaust_pile


def test_upgraded_synchronization_preserves_existing_exhaust():
    state = make_battle()
    target = create_card('card.lightless_prayer')
    synchronize(state, target, True)
    state.active_zone = ElementZone('shade')
    state.player.draw_cards(1, game_state=state)
    assert KEYWORD_EXHAUST in target.keywords
    assert target in state.player.exhaust_pile
    assert state.enemies[0].statuses.get('abyss_gaze') > 0


@pytest.mark.parametrize('upgraded', [False, True])
@pytest.mark.parametrize('failure', ['no_target', 'unplayable'])
def test_failed_resonance_does_not_force_exhaust(upgraded, failure):
    from game.constants import KEYWORD_UNPLAYABLE

    state = make_battle()
    target = create_card('card.strike_yoirine')
    synchronize(state, target, upgraded)
    if failure == 'no_target':
        state.enemies[0].hp = 0
    else:
        target.keywords.append(KEYWORD_UNPLAYABLE)
    state.active_zone = ElementZone('shade')
    hp_before = state.enemies[0].hp
    state.player.draw_cards(1, game_state=state)
    assert state.enemies[0].hp == hp_before
    assert (target in state.player.discard_pile) is upgraded
    assert (target in state.player.exhaust_pile) is (not upgraded)
