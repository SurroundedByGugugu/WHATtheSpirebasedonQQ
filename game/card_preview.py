# -*- coding: utf-8 -*-

from game.card_cost import get_card_current_cost
from game.effects import resolve_amount
from game.x_value import is_x_cost_card, calculate_card_x_value


def _alive_enemy_parts(game_state, card, amount_spec, effect_context, attack_type="", attack_element=""):
    parts = []
    for index, enemy in enumerate(game_state.enemies):
        if not enemy.is_alive():
            continue

        value = resolve_amount(
            game_state=game_state,
            card=card,
            amount_spec=amount_spec,
            source=game_state.player,
            target=enemy,
            damage_source="played_card",
            effect_context=effect_context,
            attack_type=attack_type,
            attack_element=attack_element
        )
        from game.ats import scale_damage
        value = scale_damage(game_state, game_state.player, enemy, value)
        from game.modifiers import apply_abyss_gaze_outgoing_reduction
        value = apply_abyss_gaze_outgoing_reduction(game_state.player, enemy, value)
        parts.append("[{}]{}".format(index, value))

    return parts


def _preview_effect(game_state, card, effect, effect_context):
    op = effect.get("op")
    if op == 'lizhou_card':
        from game.lizhou import key, free, order_cost
        parts = []
        if 'order' in card.card_vars:
            price = order_cost(game_state, card)
            parts.append('免费触发调序效果' if free(game_state, card) or price == 0 else '调序{}，当前{}'.format(
                price, game_state.player.statuses.get('lizhou_order')))
        if key(card) == 'tiny_annihilation':
            parts.append('本次实际降费差{}'.format(max(0, 92-get_card_current_cost(game_state, card))))
        if key(card) == 'spinning_stardust':
            count = getattr(card, 'lizhou_spins', 0) if getattr(card, 'lizhou_spin_turn', -1) == game_state.turn_count else 0
            parts.append('攻击{}次'.format(1+count//card.card_vars['interval']))
        return '；'.join(parts)
    if op == "watcher_card":
        from game.watcher import preview
        return preview(game_state, card, effect_context)
    if op == "defect_card":
        from game.defect import preview
        return preview(game_state, card, effect_context)
    if op == "conditional_followup":
        # 基础攻击始终执行；条件仅控制后续抽牌、状态或费用。
        return "；".join(filter(None, (
            _preview_effect(game_state, card, child, effect_context)
            for child in effect.get("effects", [])
        )))
    attack_type = effect.get("attack_type", getattr(card, "attack_type", ""))
    attack_element = effect.get("attack_element", getattr(card, "attack_element", ""))


    if op == "consume_rock_layer_to_context":
        from game.modifiers import get_status_value
        from game.suzuri_rock import calculate_ratio_rock_consume

        current = get_status_value(game_state.player, "rock_layer")
        context_key = effect.get("context_key", "consumed_rock")
        mode = effect.get("mode", "amount")

        if mode == "all":
            consumed = current
        elif mode == "ratio":
            consumed = calculate_ratio_rock_consume(
                current,
                float(effect.get("ratio", 1.0) or 1.0),
                rounding=str(effect.get("rounding", "ceil") or "ceil")
            )
        else:
            consumed = 0

        effect_context[context_key] = consumed
        return ""

    if op == "deal_damage":
        target = effect.get("target", "selected_enemy")
        if target in ("selected_enemy", "enemy"):
            parts = _alive_enemy_parts(
                game_state,
                card,
                effect.get("amount"),
                effect_context,
                attack_type=attack_type,
                attack_element=attack_element
            )
            if parts:
                return "伤害 " + "/".join(parts)
        return ""

    if op in ("deal_damage_all_enemies", "deal_damage_random_enemies"):
        parts = _alive_enemy_parts(
            game_state,
            card,
            effect.get("amount"),
            effect_context,
            attack_type=attack_type,
            attack_element=attack_element
        )
        if parts:
            label = "全体伤害" if op == "deal_damage_all_enemies" else "随机伤害"
            return label + " " + "/".join(parts)
        return ""

    if op == "gain_block":
        target = effect.get("target", "self")
        if target in ("self", None):
            value = resolve_amount(
                game_state=game_state,
                card=card,
                amount_spec=effect.get("amount"),
                source=game_state.player,
                target=game_state.player,
                block_source="played_card",
                effect_context=effect_context
            )
            return "格挡 {}".format(value)
        return ""

    if op == "repeat_x":
        x = int(effect_context.get("x", 0))
        child_parts = []

        for child_effect in effect.get("effects", []):
            text = _preview_effect(game_state, card, child_effect, effect_context)
            if text:
                child_parts.append(text)

        if child_parts:
            return "；".join(child_parts) + " ×{}".format(x)

        return "X ×{}".format(x)

    return ""


def format_card_actual_preview(game_state, card):
    if game_state is None:
        return ""

    effect_context = {}

    if is_x_cost_card(card):
        x, _ = calculate_card_x_value(
            game_state=game_state,
            card=card,
            raw_x=game_state.player.cost
        )
        effect_context = {
            "raw_x": game_state.player.cost,
            "x": x,
            "spent_cost": game_state.player.cost,
        }

    from game.lizhou import card_state_text
    parts = [card_state_text(card)] if card_state_text(card) else []
    if not is_x_cost_card(card):
        current_cost = get_card_current_cost(game_state, card)
        try:
            base_cost = int(card.cost)
        except (TypeError, ValueError):
            base_cost = card.cost

        if current_cost != base_cost:
            parts.append("费用 {}".format(current_cost))
            
    for effect in getattr(card, "effects", []):
        from game.zone.zone_utils import get_effective_zone_element_for_card
        effect_context["zone_element"] = get_effective_zone_element_for_card(
            game_state, card, effect, effect_context,
        )
        text = _preview_effect(game_state, card, effect, effect_context)
        if text:
            parts.append(text)

    if not parts:
        return ""

    return "实际：" + "；".join(parts)
