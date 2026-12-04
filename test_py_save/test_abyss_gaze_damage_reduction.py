import pytest

from data.card.AAAregistry import create_card
from data.enemy.base_enemy import EnemyIntent
from game.card_preview import format_card_actual_preview
from game.damage import deal_damage
from game.engine import play_card, process_enemy_action
from game.intent_preview import preview_enemy_attack_damage
from test_py_save.test_abyss_combat_regressions import make_battle


@pytest.mark.parametrize('hp,expected', [(19, 9), (20, 18), (21, 18)])
def test_gaze_threshold_is_strict_and_intent_matches_damage(hp, expected):
    state = make_battle()
    enemy = state.enemies[0]
    enemy.hp = hp
    enemy.statuses.set('abyss_gaze', 20)
    enemy._locked_intent = EnemyIntent(kind='attack', value=20)
    assert preview_enemy_attack_damage(state, enemy, 20) == expected
    state.player.block = 3
    before = state.player.hp
    process_enemy_action(state, enemy)
    assert before - state.player.hp == expected - 3
    assert enemy.statuses.get('abyss_gaze') == 20


def test_hp_changes_between_hits_update_reduction():
    state = make_battle()
    enemy = state.enemies[0]
    enemy.hp = 21
    enemy.statuses.set('abyss_gaze', 20)
    state.player.statuses.set('thorns', 2)
    enemy._locked_intent = EnemyIntent(kind='attack', value=20, repeat=2)
    before = state.player.hp
    process_enemy_action(state, enemy)
    assert before - state.player.hp == 18 + 9
    enemy.hp = 21
    assert preview_enemy_attack_damage(state, enemy, 20) == 18


@pytest.mark.parametrize('kind', ['attack', 'effect', 'thorns', 'orb'])
def test_outgoing_damage_halves_once_and_rounds_down(kind):
    state = make_battle()
    enemy = state.enemies[0]
    enemy.statuses.set('abyss_gaze', enemy.hp + 1)
    before = state.player.hp
    deal_damage(state, enemy, state.player, 11, damage_kind=kind)
    assert before - state.player.hp == 5


def test_player_card_preview_and_damage_include_existing_attack_penalty():
    state = make_battle()
    state.player.statuses.set('abyss_gaze', state.player.hp + 1)
    card = create_card('card.strike_yoirine')
    # 6 × 0.9 向下取整为 5，再减半为 2。
    assert '[0]2' in format_card_actual_preview(state, card)
    state.player.hand = [card]
    before = state.enemies[0].hp
    play_card(state, 0, 0)
    assert before - state.enemies[0].hp == 2


def test_life_loss_self_poison_and_sourceless_damage_are_unchanged():
    state = make_battle()
    enemy = state.enemies[0]
    enemy.statuses.set('abyss_gaze', enemy.hp + 1)
    before = state.player.hp
    deal_damage(state, enemy, state.player, 11, damage_kind='hp_loss', ignore_block=True)
    deal_damage(state, None, state.player, 11, damage_kind='environment')
    assert before - state.player.hp == 22
    before = enemy.hp
    deal_damage(state, enemy, enemy, 11, damage_kind='poison', ignore_block=True)
    assert before - enemy.hp == 11


def test_shade_hit_still_clears_gaze_and_restores_outgoing_damage():
    state = make_battle()
    enemy = state.enemies[0]
    enemy.hp = 100
    enemy.statuses.set('abyss_gaze', 101)
    assert preview_enemy_attack_damage(state, enemy, 20) == 9
    deal_damage(state, state.player, enemy, 1, attack_element='shade')
    assert enemy.statuses.get('abyss_gaze') == 0
    assert preview_enemy_attack_damage(state, enemy, 20) == 20
