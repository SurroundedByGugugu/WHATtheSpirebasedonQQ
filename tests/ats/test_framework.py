"""ATS 框架回归；临时测试卡/光灵只由 fixture 注册，不进入正式内容。"""
import copy
import json
import random
from types import SimpleNamespace

import pytest

from app.game_service import GameService
from data.ats.registry import AURORIAN_REGISTRY, AurorianTemplate, NAVIGATOR_ID, build_starting_deck
from data.card.AAAregistry import CARD_REGISTRY, create_card
from data.card.base_card import CardTemplate
from data.content_gate import (get_content_mode, is_content_enabled, private_content_session,
                               set_content_mode, set_private_content_enabled)
from game.ats import AtsBattleState, COLORS
from game.damage import deal_damage
from game.engine import end_turn, play_card, start_battle, start_battle_with_player
from game.node.node_shop import create_shop_state, get_card_shop_pool
from game.reward import get_card_reward_pool, roll_card_rewards
from game.run_engine import create_player_for_battle, start_run


@pytest.fixture
def content(monkeypatch):
    owners = [f"aurorian.ats.fixture_{i}" for i in range(11)]
    factories = {}
    for index, owner in enumerate([NAVIGATOR_ID, *owners]):
        card_id = f"card.ats.fixture_{index}"

        def factory(card_id=card_id, owner=owner):
            return CardTemplate(card_id=card_id, name="测试框架卡", card_type="attack", cost=1,
                                target="enemy", description="仅测试", quantity="common",
                                owner_character_id=owner, card_vars={"damage": 20},
                                effects=[{"op": "deal_damage", "target": "selected_enemy",
                                          "amount": {"base_var": "damage", "modifier_profile": "attack_damage"}}])
        factories[card_id] = factory
        monkeypatch.setitem(CARD_REGISTRY, card_id, factory)
        if owner != NAVIGATOR_ID:
            monkeypatch.setitem(AURORIAN_REGISTRY, owner, AurorianTemplate(
                owner, f"测试光灵{index}", starting_deck_ids=(card_id,)))
    return owners, factories


def make_run(content, session="test:ats"):
    owners, _ = content
    set_content_mode("ats", session)
    run, _ = start_run(session, NAVIGATOR_ID, seed=83, ats_aurorian_ids=owners[:10])
    return run


def make_battle(content):
    run = make_run(content)
    with private_content_session(run.session_id, run):
        battle, _ = start_battle_with_player(run.session_id, NAVIGATOR_ID, create_player_for_battle(run),
                                            ["enemy.test_dummy"], seed=11, run_state=run)
    run.current_battle = battle
    return run, battle


def test_empty_production_library_does_not_start_or_fallback():
    service = GameService()
    service.handle_message("test:empty-ats", "u", "/card mode ats")
    reply = service.handle_message("test:empty-ats", "u", "/card new")
    assert "待填充" in reply
    assert service.get_run("test:empty-ats") is None
    assert not AURORIAN_REGISTRY


def test_selection_validation_and_configurable_count(content):
    owners, _ = content
    assert len(build_starting_deck(owners[:10])) == 10
    assert len(build_starting_deck(owners[:2], 2)) == 2
    for ids, count in ((owners[:1], 10), (owners[:1] * 2, 2), (("unknown",), 1), ((), 0)):
        with pytest.raises(ValueError):
            build_starting_deck(ids, count)


def test_three_modes_sessions_and_private_compatibility(content):
    from app.game_service import CHARACTER_CHOICES
    assert NAVIGATOR_ID not in {item["character_id"] for item in CHARACTER_CHOICES}
    owners, _ = content
    for mode in ("original", "private", "ats"):
        session = "test:mode:" + mode
        set_content_mode(mode, session)
        with private_content_session(session):
            assert is_content_enabled("card", "card.ats.fixture_0") == (mode == "ats")
            assert is_content_enabled("character", NAVIGATOR_ID) == (mode == "ats")
            assert is_content_enabled("card", "card.strike_lumine") == (mode == "private")
            assert is_content_enabled("card", "card.clothesline") == (mode != "ats")
    set_private_content_enabled(True, "test:mode:ats")
    assert get_content_mode("test:mode:ats") == "private"
    assert get_content_mode("test:mode:original") == "original"


def test_run_lock_and_deck_derived_from_selection(content):
    owners, _ = content
    service, session = GameService(), "test:selection"
    send = lambda cmd: service.handle_message(session, "u", cmd)
    send("/card mode ats")
    send("/card ats count 2")
    send("/card ats select " + " ".join(owners[:2]))
    send("/card new")
    run = service.get_run(session)
    assert run.content_mode == "ats"
    assert run.ats_aurorian_ids == tuple(owners[:2])
    assert {card.owner_character_id for card in run.master_deck} == set(owners[:2])
    assert "固定" in send("/card mode private")
    assert "固定" in send("/card ats clear")
    assert "不能" in send("/card private on")
    # 外部会话设置改变也不能更改已开始 Run 的内容。
    set_private_content_enabled(True, session)
    assert "ATS" in send("/card mode")
    send("/card exit")
    send("/card yes")
    assert service.get_run(session) is None
    assert "纯原作" in send("/card mode original")


def test_reward_shop_and_transform_include_navigator_and_selected_only(content):
    run = make_run(content)
    expected = {"card.ats.fixture_" + str(i) for i in range(11)}
    # 显式 Run 参数独立于当前会话的默认私货开关。
    assert set(get_card_reward_pool(run)) == expected
    assert set(get_card_shop_pool(owner_character_id=NAVIGATOR_ID, run_state=run)) == expected
    from game.deck_utils import get_transform_candidate_ids
    assert set(get_transform_candidate_ids(run, run.master_deck[0])) == expected
    from data.relic.AAAregistry import create_relic
    run.relics.append(create_relic("relic.prismatic_shard"))
    assert set(get_card_reward_pool(run)) == expected
    assert {card.card_id for card in roll_card_rewards(30, random.Random(17), 0, run)} == expected
    with private_content_session(run.session_id, run):
        shop = create_shop_state(run, seed=34)
        for item in shop.items:
            if item.item_type == "card":
                card = item.payload["card"]
                assert not card.owner_character_id or card.card_id in expected
        colorless = get_card_shop_pool(unowned_only=True, run_state=run)
        assert colorless and all(not create_card(card_id).owner_character_id for card_id in colorless)
        assert not is_content_enabled("card", "card.ats.fixture_11")
        assert not is_content_enabled("relic", "relic.warm_granite")
        assert not is_content_enabled("event", "event.software_shop")
        assert not is_content_enabled("encounter", "encounter.corsoal_single")


def test_empty_ats_reward_and_shop_remain_empty():
    run = SimpleNamespace(content_mode="ats", ats_aurorian_ids=(), relics=[])
    assert get_card_reward_pool(run) == []
    assert get_card_shop_pool(owner_character_id=NAVIGATOR_ID, run_state=run) == []


def test_grid_rainbow_manual_refresh_and_snapshot_random_state():
    ats = AtsBattleState(rng=random.Random(123))
    assert len(ats.tiles) == 4 and all(len(row) == 5 for row in ats.tiles)
    assert all(color in COLORS for row in ats.tiles for color in row)
    ats.tiles = [["red"] * 5 for _ in range(4)]
    ats.set_tile(0, 0, "rainbow")
    assert ats.count("red") == 20 and ats.count("blue") == 1 and ats.count("rainbow") == 1
    ats.convert_tiles("red", "blue")
    assert ats.count("blue") == 20 and ats.count("green") == 1
    saved = copy.deepcopy(ats)
    ats.refresh_tiles()
    saved.refresh_tiles()
    assert ats.tiles == saved.tiles and ats.count("rainbow") == 0
    for args in ((-1, 0, "red"), (0, 5, "blue"), (0, 0, "purple")):
        with pytest.raises(ValueError):
            ats.set_tile(*args)


@pytest.mark.parametrize("distance,expected", [(-5, 15), (-4, 16), (0, 20), (4, 24), (5, 25)])
def test_distance_damage_both_directions_and_preview(content, distance, expected):
    run, battle = make_battle(content)
    battle.ats.set_distance(distance)
    player, enemy = battle.player, battle.enemies[0]
    enemy.hp = enemy.max_hp = 1000
    player.block = enemy.block = 0
    old_hp = enemy.hp
    deal_damage(battle, player, enemy, 20)
    assert old_hp - enemy.hp == expected
    old_hp = player.hp
    deal_damage(battle, enemy, player, 20)
    assert old_hp - player.hp == expected
    from game.intent_preview import preview_enemy_attack_damage
    from game.card_preview import format_card_actual_preview
    assert preview_enemy_attack_damage(battle, enemy, 20) == expected
    card = create_card("card.ats.fixture_0")
    assert f"[0]{expected}" in format_card_actual_preview(battle, card)
    player.hand, player.cost = [card], 3
    old_hp = enemy.hp
    play_card(battle, 0, 0)
    assert old_hp - enemy.hp == expected  # 不重复乘算


def test_turn_decay_no_grid_refresh_and_battle_reset(content):
    run, battle = make_battle(content)
    battle.ats.set_distance(99)
    assert battle.ats.distance == 5
    battle.ats.set_tile(0, 0, "rainbow")
    tiles = copy.deepcopy(battle.ats.tiles)
    end_turn(battle)
    assert battle.turn_count == 2 and battle.ats.distance == 4
    assert battle.ats.tiles == tiles
    battle.ats.set_distance(-99)
    end_turn(battle)
    assert battle.ats.distance == -4 and battle.ats.tiles == tiles
    battle.ats.set_distance(-1)
    battle.ats.start_turn()
    battle.ats.start_turn()
    assert battle.ats.distance == 0
    again, _ = start_battle_with_player(run.session_id, NAVIGATOR_ID, create_player_for_battle(run),
                                       ["enemy.test_dummy"], seed=8, run_state=run)
    assert again.ats.distance == 0 and again.ats.count("rainbow") == 0
    assert "光色格子" in again.status_text()


def test_effects_color_scaling_hp_loss_and_normal_battle_isolation(content):
    run, battle = make_battle(content)
    from game.effects import EFFECT_HANDLERS, resolve_amount
    card = create_card("card.ats.fixture_0")
    battle.ats.tiles = [["blue"] * 5 for _ in range(4)]
    effect = {"op": "ats_set_tile", "row": 0, "column": 0, "color": "rainbow"}
    EFFECT_HANDLERS[effect["op"]](battle, card, effect, 0, {})
    assert resolve_amount(battle, card, {"base": 2, "ats_color": "red", "ats_multiplier": 3}) == 5
    effect = {"op": "ats_distance", "amount": 5}
    EFFECT_HANDLERS[effect["op"]](battle, card, effect, 0, {})
    assert battle.ats.distance == 5
    old_hp = battle.player.hp
    deal_damage(battle, battle.player, battle.player, 8, damage_kind="hp_loss", ignore_block=True)
    assert old_hp - battle.player.hp == 8
    normal, _ = start_battle("test:normal", "character.armored_warrior", ["enemy.test_dummy"], seed=8)
    assert normal.ats is None
    assert "光色格子" not in normal.status_text()


def test_web_module_setup_status_and_catalog(content, monkeypatch):
    from web import bridge
    monkeypatch.setattr(bridge, "service", GameService())
    owners, _ = content
    try:
        set_private_content_enabled(True, bridge.SESSION)
        data = json.loads(bridge.dispatch(""))
        assert not any(".ats." in card["id"] for card in data["compendium"]["cards"])
        data = json.loads(bridge.dispatch("/card mode ats"))
        assert data["contentMode"] == "ats" and data["atsSetup"]["count"] == 10
        assert [item["character_id"] for item in data["characters"]] == [NAVIGATOR_ID]
        bridge.dispatch("/card ats select " + " ".join(owners[:10]))
        bridge.dispatch("/card new")
        bridge.dispatch("/card testroom battle")
        status = bridge.snapshot()["run"]["combatStatus"]["ats"]
        assert len(status["tiles"]) == 4 and status["damageMultiplier"] == 1.0
        assert bridge.snapshot()["atsSetup"]["locked"]
    finally:
        set_private_content_enabled(True, bridge.SESSION)
