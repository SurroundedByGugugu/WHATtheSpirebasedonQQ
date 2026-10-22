import pytest

from data.card.AAAregistry import create_card
from data.card.upgrade_rules import upgrade_card
from data.card.enchantment_rules import get_card_enchantment_stacks
from data.zones.element_zones import ElementZone
from game.engine import play_card, choose_pending_abyss_index_card
from test_py_save.test_abyss_combat_regressions import make_battle


@pytest.mark.parametrize('upgraded', [False, True])
@pytest.mark.parametrize('zone', [None, 'shade', 'extreme_shade'])
@pytest.mark.parametrize('has_target', [False, True])
def test_abyss_index_power_fixed_loss_and_removal(upgraded, zone, has_target):
    state = make_battle()
    if zone:
        state.active_zone = ElementZone('shade', duration=3, is_extreme=zone == 'extreme_shade')
    card = create_card('card.abyss_index')
    if upgraded:
        card = upgrade_card(card)
    assert card.card_type == 'power'
    assert card.attack_element == 'shade'
    assert card.cost == 1
    target = create_card('card.defend_yoirine')
    state.player.hand = [card]
    state.player.draw_pile = [target] if has_target else []
    state.player.block = 20
    play_card(state, 0)
    assert state.player.hp == 99
    assert state.player.block == 20
    if has_target:
        choose_pending_abyss_index_card(state, 0)
        assert get_card_enchantment_stacks(target, 'index_shade_plus' if upgraded else 'index_shade') == 1
    assert state.pending_choice is None
    assert not any(item is card for pile in ('hand', 'draw_pile', 'discard_pile', 'exhaust_pile')
                   for item in getattr(state.player, pile))
