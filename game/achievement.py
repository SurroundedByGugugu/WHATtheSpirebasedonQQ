# -*- coding: utf-8 -*-


def check_run_end_achievements(run_state):
    """
    Run 结束时检查成就。

    """
    run_state.init_reward_stats_if_needed()

    unlocked = {}

    eligible_cards = [card for card in run_state.master_deck if card.card_type != "curse"]
    if eligible_cards and all(card.upgraded for card in eligible_cards):
        unlocked["我已神化"] = "结束 Run 时，牌组中所有非诅咒牌均已升级。"

    if (
        run_state.reward_stats.get("gold_offered", 0) > 0
        and run_state.reward_stats.get("gold_taken", 0) == 0
    ):
        unlocked["谁要这个？"] = "一局游戏中没有拾起任何金币。"

    for achievement_name in unlocked:
        if achievement_name not in run_state.achievements:
            run_state.achievements.append(achievement_name)

    return unlocked


def format_run_summary(run_state, message, unlocked):
    achievements = format_unlocked_achievements(unlocked)
    from game.map_modes import MODE_NAMES, uses_stacks
    from game.route import get_node_act
    node = run_state.get_current_node()
    upgraded = sum(bool(getattr(card, "upgraded", False)) for card in run_state.master_deck)
    lines = [message, "", "=== 本局战报 ===",
             f"{run_state.character_name} · {MODE_NAMES[run_state.map_mode]} · 种子 {run_state.run_seed}",
             f"终点：第 {get_node_act(node)} 幕 · {getattr(node, 'name', '起点')}  |  已完成 {len(run_state.completed_node_ids)} 个节点",
             f"生命 {run_state.hp}/{run_state.max_hp} · 金币 {run_state.gold}",
             f"牌组 {len(run_state.master_deck)} 张（升级 {upgraded}）· 遗物 {len(run_state.relics)} 件"]
    if uses_stacks(run_state):
        lines.append(f"本幕移动 {run_state.stack_moves}/15")
    if achievements:
        lines.extend(["", achievements])
    return "\n".join(lines)


def format_unlocked_achievements(unlocked):
    if not unlocked:
        return ""

    lines = []
    lines.append("=== 解锁成就 ===")

    for key,value in unlocked.items():
        lines.append("【{}】:{}".format(key,value))

    return "\n".join(lines)
