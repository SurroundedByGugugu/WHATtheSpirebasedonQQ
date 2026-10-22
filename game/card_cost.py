# -*- coding: utf-8 -*-

from game.x_value import is_x_cost_card
from game.modifiers import get_status_value

def get_card_current_cost(game_state, card):
    """
    返回卡牌当前实际费用。

    当前支持：
    - 以血还血：本场战斗中玩家每失去生命一次，费用 -1
    """
    if is_x_cost_card(card):
        return card.cost

    if game_state is not None:
        if getattr(card, "mummified_hand_free_turn", None) == game_state.turn_count:
            return 0
        from game.lizhou import free
        if free(game_state, card):
            return 0

    # 蓝蜡烛允许打出的诅咒牌按 0 费处理。
    # 医药箱只开放状态牌的打出权限，不改变状态牌自身费用。
    if game_state is not None:
        player = getattr(game_state, "player", None)
        relic_ids = {
            getattr(relic, "relic_id", "")
            for relic in getattr(player, "relics", []) or []
        }
        card_type = getattr(card, "card_type", "")

        if card_type == "curse" and "relic.blue_candle" in relic_ids:
            return 0

    try:
        current_cost = int(card.cost)
    except (TypeError, ValueError):
        return card.cost

    temporary_cost_override = getattr(card, "temporary_cost_override", None)
    if temporary_cost_override is not None:
        try:
            current_cost = int(temporary_cost_override)
        except (TypeError, ValueError):
            pass
    else:
        for rule in getattr(card, "cost_rules", []):
            op = rule.get("op")

            if op == "defect_power_discount":
                current_cost -= int(getattr(game_state, "defect_powers_played", 0))
            elif op == "reduce_by_player_life_loss_count":
                count = int(getattr(game_state, "player_life_loss_count_this_battle", 0))
                amount_per_loss = int(rule.get("amount_per_loss", 1))
                current_cost -= count * amount_per_loss

            elif op == "increase_by_player_life_loss_count":
                count = int(getattr(game_state, "player_life_loss_count_this_battle", 0))
                amount_per_loss = int(rule.get("amount_per_loss", 1))
                current_cost += count * amount_per_loss

            elif op == "reduce_by_player_discarded_this_turn":
                count = int(getattr(game_state, "player_discarded_cards_this_turn", 0))
                amount_per_discard = int(rule.get("amount_per_discard", 1))
                current_cost -= count * amount_per_discard

            elif op == "reduce_if_active_zone":
                from game.zone.zone_utils import normalize_element

                zone = getattr(game_state, "active_zone", None)
                wanted_element = normalize_element(rule.get("element", ""))
                current_element = normalize_element(getattr(zone, "element", ""))

                if zone is not None and wanted_element and current_element == wanted_element:
                    current_cost -= int(rule.get("amount", 1))

    if (
        game_state is not None
        and getattr(card, "card_type", "") == "skill"
        and get_status_value(game_state.player, "corruption") > 0
    ):
        current_cost = 0
    if game_state is not None and card.card_type == "attack" and game_state.player.statuses.get("w_swivel"):
        current_cost = 0
    min_cost = 0
    for rule in getattr(card, "cost_rules", []):
        if "min_cost" in rule:
            min_cost = int(rule.get("min_cost", 0))

    if is_abyssal_whisper_discount_active(game_state, card):
        min_cost = min(min_cost, -1)
        current_cost -= 1

    current_cost -= int(getattr(card, 'lizhou_discount', 0))
    if current_cost < min_cost:
        current_cost = min_cost

    return current_cost


def is_abyssal_whisper_discount_active(game_state, card):
    if game_state is None or card is None:
        return False

    player = getattr(game_state, "player", None)
    zone = getattr(game_state, "active_zone", None)

    if player is None or zone is None:
        return False

    has_abyssal_whisper = any(
        getattr(relic, "relic_id", "") == "relic.abyssal_whisper"
        for relic in getattr(player, "relics", []) or []
    )

    if not has_abyssal_whisper:
        return False

    try:
        if zone.is_expired():
            return False
    except Exception:
        pass

    if str(getattr(zone, "element", "") or "").strip().lower() != "shade":
        return False

    return (
        getattr(card, "card_type", "") == "power"
        and str(getattr(card, "attack_element", "") or "").strip().lower() == "shade"
    )


def get_x_cost_spent_cost(game_state, card, raw_x):
    """
    X 本身仍取打出前费用 raw_x。
    〈深渊的诱语〉只改变实际支付费用。

    例：
    当前 3 费打出【深渊共生】：
    - X = 3
    - 若诱语生效，实际消耗 2

    当前 0 费打出【深渊共生】：
    - X = 0
    - 若诱语生效，实际消耗 -1，等效恢复 1 费
    """
    from game.lizhou import free
    if game_state is not None and free(game_state, card):
        return 0
    raw_x = int(raw_x)

    if game_state is not None and card.card_type == "attack" and game_state.player.statuses.get("w_swivel"):
        return 0

    if is_abyssal_whisper_discount_active(game_state, card):
        return raw_x - 1

    return raw_x
