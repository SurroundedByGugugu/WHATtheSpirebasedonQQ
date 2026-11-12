# -*- coding: utf-8 -*-

from dataclasses import dataclass, field
from typing import List, Any


@dataclass
class GameState:
    """
    一场战斗的完整状态。

    注意：
    GameState 不认识 QQ，不认识 LLOB。
    它只保存战斗状态。
    """

    session_id: str
    character_id: str
    player: Any
    enemies: List[Any]

    turn_count: int = 1
    battle_over: bool = False
    victory: bool = False
    # 需要玩家继续选择的临时流程。
    pending_choice: Any = None
    pending_choice_queue: List[Any] = field(default_factory=list)

    # 旧式 pending_* 字段仍保留，后续逐步迁移到 pending_choice。
    pending_discard_selection: bool = False
    pending_discard_source: str = ""
    pending_discard_min_count: int = 0
    pending_discard_max_count: Any = None
    pending_discard_source_card: Any = None
    pending_discard_target_index: int = 0
    pending_discard_after_effects: List[Any] = field(default_factory=list)
    pending_discard_to_draw_selection: bool = False
    pending_discard_to_draw_source: str = ""
    pending_discard_to_draw_options: List[Any] = field(default_factory=list)
    
    pending_exhaust_hand_selection: bool = False
    pending_exhaust_hand_source: str = ""
    pending_exhaust_hand_options: List[Any] = field(default_factory=list)
    pending_exhaust_hand_source_card: Any = None
    pending_exhaust_hand_target_index: int = 0
    pending_exhaust_hand_required_card_types: List[str] = field(default_factory=list)
    pending_exhaust_hand_after_effects: List[Any] = field(default_factory=list)

    pending_hand_to_draw_top_selection: bool = False
    pending_hand_to_draw_top_source: str = ""
    pending_hand_to_draw_top_options: List[Any] = field(default_factory=list)

    pending_upgrade_hand_selection: bool = False
    pending_upgrade_hand_source: str = ""
    pending_upgrade_hand_options: List[Any] = field(default_factory=list)

    pending_duplicate_hand_selection: bool = False
    pending_duplicate_hand_source: str = ""
    pending_duplicate_hand_options: List[Any] = field(default_factory=list)
    pending_duplicate_hand_count: int = 0
    
    pending_exhume_selection: bool = False
    pending_exhume_source: str = ""
    pending_exhume_options: List[Any] = field(default_factory=list)

    # 药水带来的选择流程：攻击/技能/能力药水、液态记忆、万灵药水。
    pending_potion_card_selection: bool = False
    pending_potion_card_source: str = ""
    pending_potion_card_options: List[Any] = field(default_factory=list)
    pending_potion_card_copy_count: int = 1
    pending_potion_card_mode: str = ""

    pending_elixir_selection: bool = False
    pending_elixir_source: str = ""
    pending_elixir_options: List[Any] = field(default_factory=list)
    pending_elixir_max_count: int = 0

    # 先占位，后续 zone / field 系统接这里
    active_zone: Any = None
    active_fields: List[Any] = field(default_factory=list)

    # 本场战斗已经打出过的牌对象，用于“第一次打出”类效果。
    played_card_keys_this_battle: set = field(default_factory=set)

    # 本场战斗中，玩家因为自身行动造成的实际 HP 损失次数。
    # 用于【渊蚀】这类只关心“自我代价”的效果。
    player_self_action_hp_loss_count_this_battle: int = 0
    # 本场战斗中，玩家因为自身行动造成的实际 HP 损失总量。
    # 例如一次自伤 2 点，则 count +1，total +2。
    player_self_action_hp_loss_total_this_battle: int = 0

    # 本回合中，玩家因为自身行动造成的实际 HP 损失次数。
    player_self_action_hp_loss_count_this_turn: int = 0
    # 本回合中，玩家因为自身行动造成的实际 HP 损失总量。
    player_self_action_hp_loss_total_this_turn: int = 0

    # 本场战斗中，玩家 HP 实际减少的次数。
    # 每次 real_damage > 0 记 1 次，不按损失点数累计。
    player_life_loss_count_this_battle: int = 0

    # 本回合玩家是否实际失去过 HP。
    player_lost_hp_this_turn: bool = False
    # 本回合玩家实际失去的 HP 总量，暂时备用。
    player_lost_hp_total_this_turn: int = 0

    # 本回合玩家已经打出的攻击牌数量。
    # 用于火焰吐息·旧：即使能力牌在中途打出，也要统计此前的攻击牌。
    player_card_type_played_counts_this_turn: dict = field(default_factory=lambda: {
        "attack": 0,
        "skill": 0,
        "power": 0,
        "status": 0,
        "curse": 0,
    })
    # 本回合玩家主动丢弃过的牌数量。
    # 用于【隐秘打击】等效果。
    player_discarded_cards_this_turn: int = 0

    # 本场战斗中，击败盗贼后可以返还的被偷金币。
    # 每个元素形如：{"source": "抢劫的", "amount": 15}
    stolen_gold_rewards: List[Any] = field(default_factory=list)
    ats: Any = None

    def get_alive_enemies(self):
        return [enemy for enemy in self.enemies if enemy.is_alive()]

    def is_all_enemies_dead(self):
        return len(self.get_alive_enemies()) == 0

    def counter_relics_text(self):
        relics = getattr(self.player, "relics", []) or []
        if not relics:
            return ""

        lines = []
        from game.display_names import format_relic_display_name

        for relic in relics:
            relic_id = getattr(relic, "relic_id", "")
            name = format_relic_display_name(relic)

            if relic_id == "relic.incense_burner":
                count = int(getattr(relic, "turn_counter", 0) or 0)
                lines.append("{} {}/6".format(name, count % 6))
            elif relic_id == "relic.happy_flower":
                count = int(getattr(relic, "turn_counter", 0) or 0)
                lines.append("{} {}/3".format(name, count % 3))
            elif relic_id == "relic.letter_opener":
                counts = getattr(self, "player_card_type_played_counts_this_turn", {}) or {}
                count = int(counts.get("skill", 0) or 0)
                lines.append("{} 本回合技能 {}/3".format(name, count % 3))
            elif relic_id == "relic.ink_bottle":
                count = int(getattr(relic, "card_count", 0) or 0)
                lines.append("{} {}/10".format(name, count % 10))
            elif relic_id == "relic.pen_nib":
                count = int(getattr(relic, "attack_count", 0) or 0)
                lines.append("{} 攻击 {}/10".format(name, count % 10))
            elif relic_id == "relic.nunchaku":
                count = int(getattr(relic, "attack_count", 0) or 0)
                lines.append("{} 攻击 {}/10".format(name, count % 10))
            elif relic_id == "relic.sundial":
                count = int(getattr(relic, "shuffle_count", 0) or 0)
                lines.append("{} 洗牌 {}/3".format(name, count % 3))
            elif relic_id == "relic.keystone_of_the_tomb":
                count = int(getattr(relic, "skill_play_count", 0) or 0)
                lines.append("{} 技能 {}/6（总 {}）".format(name, count % 6, count))

        if not lines:
            return ""
        return "遗物计数：" + "；".join(lines)

    def status_text(self):
        lines = []
        lines.append("=== 战斗状态 ===")
        lines.append("回合：{}".format(self.turn_count))
        lines.append(self.player.status_text())
        if self.ats is not None:
            lines.append(self.ats.status_text())
        from game.pending_choice import format_pending_choice_hint
        pending_hint = format_pending_choice_hint(self)
        if pending_hint:
            lines.append(pending_hint)
        from game.orbs import rack, format_orbs
        if rack(self.player).capacity or self.player.statuses.get("focus"):
            lines.append(format_orbs(self.player, self))
        counter_text = self.counter_relics_text()
        if counter_text:
            lines.append(counter_text)

        lines.append("")
        lines.append("敌人：")

        for index, enemy in enumerate(self.enemies):
            lines.append("[{}] {}".format(index, enemy.status_text(self)))

        if self.active_zone is not None:
            lines.append("")
            lines.append("当前 Zone：{}".format(self.active_zone))

        if self.active_fields:
            lines.append("")
            lines.append("当前 Field：{}".format(", ".join([str(x) for x in self.active_fields])))

        if self.battle_over:
            lines.append("")
            if self.victory:
                lines.append("战斗结束：胜利。")
            else:
                lines.append("战斗结束：失败。")

        return "\n".join(lines)
