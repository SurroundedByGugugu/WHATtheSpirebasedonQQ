import pytest

from data.card.AAAregistry import create_card
from game.engine import (
    choose_pending_potion_card,
    has_pending_player_choice,
    play_card,
    queue_nilrys_codex_selection,
    queue_toolbox_selection,
    queue_four_color_nectar_selection,
)
from game.pending_choice import pending_choice_is
from test_py_save.test_pending_toolbox_and_dance_regressions import make_service_battle
from web.bridge import battle_selection


def setup_choice(game, kind):
    if kind == "toolbox":
        queue_toolbox_selection(game)
    elif kind == "codex":
        queue_nilrys_codex_selection(game)
    elif kind == "discovery":
        game.player.hand = [create_card("card.discovery")]
        play_card(game, 0, 0)
    else:
        game.pending_potion_card_selection = True
        game.pending_potion_card_source = "测试药水"
        game.pending_potion_card_options = [create_card("card.strike")]
        game.pending_potion_card_copy_count = 2
        game.pending_potion_card_mode = ""


@pytest.mark.parametrize("kind", ["toolbox", "codex", "discovery", "potion_pick"])
@pytest.mark.parametrize("style", ["specific", "generic", "chinese", "browser"])
def test_skip_card_choice_does_not_add_cards_or_refund_cost(kind, style):
    service, game = make_service_battle()
    setup_choice(game, kind)
    command = "toolbox" if kind == "discovery" else kind
    commands = {
        "specific": "/card " + command + " skip",
        "generic": "/card skip",
        "chinese": "/card " + command + " 跳过",
        "browser": battle_selection(game)["options"][-1]["command"],
    }
    before = [list(getattr(game.player, pile)) for pile in
              ("hand", "draw_pile", "discard_pile", "exhaust_pile")]
    cost = game.player.cost
    reply = service.handle_message(game.session_id, "tester", commands[style])
    assert "跳过" in reply or "未选择卡牌" in reply
    assert not has_pending_player_choice(game)
    assert before == [getattr(game.player, pile) for pile in
                      ("hand", "draw_pile", "discard_pile", "exhaust_pile")]
    assert game.player.cost == cost


def test_toolbox_skip_advances_only_current_choice():
    service, game = make_service_battle()
    queue_toolbox_selection(game)
    queue_four_color_nectar_selection(game)
    reply = service.handle_message(game.session_id, "tester", "/card skip")
    assert pending_choice_is(game, "four_color_nectar")
    assert "四色花蜜" in reply
    assert not game.player.hand


def test_skip_remaining_liquid_memories_keeps_first_pick_and_discard_pile():
    service, game = make_service_battle()
    first, second = create_card("card.strike"), create_card("card.defend")
    game.player.discard_pile = [first, second]
    game.pending_potion_card_selection = True
    game.pending_potion_card_source = "液态记忆"
    game.pending_potion_card_options = [first, second]
    game.pending_potion_card_mode = "liquid_memories"
    game.pending_potion_card_copy_count = 2
    choose_pending_potion_card(game, 0)
    assert game.pending_potion_card_selection
    reply = service.handle_message(game.session_id, "tester", "/card potion_pick skip")
    assert "跳过" in reply
    assert game.player.hand == [first]
    assert game.player.discard_pile == [second]
    assert not has_pending_player_choice(game)
    assert game.pending_potion_card_copy_count == 1


def test_codex_generic_skip_advances_queue():
    service, game = make_service_battle()
    queue_nilrys_codex_selection(game)
    queue_nilrys_codex_selection(game)
    service.handle_message(game.session_id, "tester", "/card skip")
    assert game.pending_nilrys_selection
    assert not game.pending_nilrys_queue
    service.handle_message(game.session_id, "tester", "/card skip")
    assert not has_pending_player_choice(game)
    assert not game.player.draw_pile
