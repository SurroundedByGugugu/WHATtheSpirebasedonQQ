"""供 ATS 卡牌与遗物复用的效果处理及光色数量缩放。"""


def color_amount(game_state, amount_spec, card_vars):
    ats = getattr(game_state, "ats", None)
    if ats is None or not amount_spec.get("ats_color"):
        return 0
    multiplier = int(card_vars.get(amount_spec.get("ats_multiplier_var"),
                                   amount_spec.get("ats_multiplier", 1)))
    return ats.count(amount_spec["ats_color"]) * multiplier


def handle_ats_effect(game_state, card, effect, target_index, effect_context):
    from game.effects import resolve_amount
    ats = getattr(game_state, "ats", None)
    if ats is None:
        return []
    op = effect["op"]
    if op == "ats_distance":
        amount = resolve_amount(game_state, card, effect.get("amount", 0), effect_context=effect_context)
        if effect.get("set", False):
            ats.set_distance(amount)
        else:
            ats.move_distance(amount)
    elif op == "ats_set_tile":
        ats.set_tile(effect["row"], effect["column"], effect["color"])
    elif op == "ats_convert_tiles":
        ats.convert_tiles(effect["from"], effect["to"])
    elif op == "ats_refresh_tiles":
        ats.refresh_tiles()
    return [ats.status_text()]


ATS_EFFECT_HANDLERS = dict.fromkeys(
    ("ats_distance", "ats_set_tile", "ats_convert_tiles", "ats_refresh_tiles"), handle_ats_effect)
