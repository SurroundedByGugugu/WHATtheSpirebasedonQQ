import pytest

from data.card.AAAregistry import create_card
from data.card.dance_cards import DANCE_CARD_IDS
from data.card.upgrade_rules import upgrade_card
from data.relic.uncommon_relics import MummifiedHandRelic
from game.battle_context import BattleContext
from game.card_cost import get_card_current_cost
from game.card_preview import format_card_actual_preview
from game.constants import EVENT_CARD_PLAY_AFTER
from game.engine import end_turn, play_card, queue_four_color_nectar_selection, queue_toolbox_selection
from game.pending_choice import pending_choice_is
from test_py_save.test_pending_toolbox_and_dance_regressions import make_battle, make_service_battle


@pytest.mark.parametrize("upgraded", [False, True])
def test_stardust_hand_discount_survives_returns_but_expires_next_turn(upgraded):
    game = make_battle()
    card = create_card("card.lizhou.spinning_stardust")
    if upgraded:
        card = upgrade_card(card)
    game.player.hand = [card]
    relic = MummifiedHandRelic()
    context = BattleContext(game_state=game, player=game.player,
                            card=create_card("card.demon_form"))
    relic.on_event(EVENT_CARD_PLAY_AFTER, context)
    for _ in range(3):
        assert get_card_current_cost(game, card) == 0
        play_card(game, 0, 0)
        assert game.player.hand == [card]
        assert game.player.cost == 3
        assert "没有可降费" in "".join(relic.on_event(EVENT_CARD_PLAY_AFTER, context))
    end_turn(game)
    assert get_card_current_cost(game, card) == 1
    assert card.cost == 1


def test_hand_discount_uses_turn_even_when_card_is_outside_piles():
    game = make_battle()
    card = create_card("card.lizhou.spinning_stardust")
    game.player.hand = [card]
    context = BattleContext(game_state=game, player=game.player,
                            card=create_card("card.demon_form"))
    relic = MummifiedHandRelic()
    relic.on_event(EVENT_CARD_PLAY_AFTER, context)
    card.temporary_cost_override = 2
    assert get_card_current_cost(game, card) == 0
    assert "没有可降费" in "".join(relic.on_event(EVENT_CARD_PLAY_AFTER, context))
    game.player.hand.clear()
    game.turn_count += 1
    assert get_card_current_cost(game, card) == 2


@pytest.mark.parametrize("command", ["dance skip", "舞 跳过", "花蜜 none", "四色花蜜 skip", "skip", "跳过"])
def test_nectar_skip_preserves_next_pending_choice(command):
    service, game = make_service_battle()
    queue_four_color_nectar_selection(game)
    queue_toolbox_selection(game)
    reply = service.handle_message(game.session_id, "tester", "/card " + command)
    assert "已跳过" in reply
    assert pending_choice_is(game, "toolbox")
    assert not game.player.hand


def test_browser_nectar_has_skip_action():
    from web.bridge import battle_selection
    game = make_battle()
    queue_four_color_nectar_selection(game)
    assert battle_selection(game)["options"][-1]["command"] == "/card dance skip"


@pytest.mark.parametrize("card_id, scaling", [("card.pounce", "dexterity"), ("card.foul_play", "strength")])
@pytest.mark.parametrize("upgraded", [False, True])
@pytest.mark.parametrize("bonus", [-12, -2, 4])
def test_new_attack_scaling_and_preview(card_id, scaling, upgraded, bonus):
    game = make_battle()
    card = create_card(card_id)
    if upgraded:
        card = upgrade_card(card)
    assert card.quantity == "uncommon" and card.cost == 1
    assert card.owner_character_id == card.attack_type == card.attack_element == ""
    game.player.statuses.set("strength", 30)
    owner = game.player if card_id == "card.pounce" else game.enemies[0]
    owner.statuses.set(scaling, bonus)
    game.player.statuses.set("weak", 1)
    game.enemies[0].statuses.set("vulnerable", 1)
    from game.modifiers import get_attack_status_multiplier
    expected = max(0, int(((10 if upgraded else 7) + bonus) *
                         get_attack_status_multiplier(game.player, game.enemies[0], "played_card")))
    assert "[0]{}".format(expected) in format_card_actual_preview(game, card)
    game.player.hand = [card]
    play_card(game, 0, 0)
    assert game.enemies[0].hp == 1000 - expected
    assert game.player.cost == 2


@pytest.mark.parametrize("card_id", DANCE_CARD_IDS)
@pytest.mark.parametrize("upgraded", [False, True])
def test_all_dance_exhaust_text_and_actual_destination(card_id, upgraded):
    game = make_battle()
    card = create_card(card_id)
    if upgraded:
        card = upgrade_card(card)
    exhaust = not (upgraded and card_id in ("card.dance.dragon_dance", "card.dance.swords_dance"))
    assert ("exhaust" in card.keywords) == exhaust
    assert ("消耗" in card.description) == exhaust
    assert ("词条：消耗" in card.summary_text()) == exhaust
    game.player.hand = [card]
    play_card(game, 0, 0)
    assert (card in game.player.exhaust_pile) == exhaust
    assert (card in game.player.discard_pile) != exhaust
    assert card not in game.player.hand
