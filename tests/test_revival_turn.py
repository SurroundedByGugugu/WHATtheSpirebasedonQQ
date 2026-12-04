import pytest

from data.potion.AAAregistry import create_potion
from data.relic.AAAregistry import create_relic
from game.engine import end_turn, start_battle


@pytest.mark.parametrize("item", ["potion.fairy_in_a_bottle", "relic.lizard_tail"])
def test_revive_during_enemy_attack_continues_into_normal_draw(item):
    battle, _ = start_battle("revival", "character.armored_warrior", seed=1)
    player = battle.player
    player.hp = 1
    if item.startswith("potion."):
        revival = create_potion(item)
        player.potions.append(revival)
    else:
        revival = create_relic(item)
        player.relics.append(revival)

    reply = end_turn(battle)

    assert revival.name in reply
    assert player.is_alive() and not battle.battle_over
    assert battle.turn_count == 2
    assert len(player.hand) == 5
    if item.startswith("potion."):
        assert revival not in player.potions
    else:
        assert revival.used
