"""ATS 距离与光色格子。每场独立，随机数状态随节点快照一起复制。"""
import random
from dataclasses import dataclass
from game.ats.board import LightBoard, COLORS, COLOR_NAMES, RAINBOW
HP_LOSS_KINDS = {"hp_loss", "lose_hp", "self_hp_loss", "life_loss", "card_hp_loss",
                 "power_hp_loss_from_card", "curse", "burn"}


@dataclass
class AtsBattleState(LightBoard):
    distance: int = 0

    def __post_init__(self):
        super().__post_init__()
        self.set_distance(self.distance)

    @property
    def damage_multiplier(self):
        return (100 + 5 * self.distance) / 100

    def set_distance(self, value):
        self.distance = max(-5, min(5, int(value)))

    def move_distance(self, amount):
        self.set_distance(self.distance + int(amount))

    def start_turn(self):
        self.move_distance(-1 if self.distance > 0 else 1 if self.distance < 0 else 0)

    def snapshot(self):
        return dict(distance=self.distance, damageMultiplier=self.damage_multiplier,
                    tiles=[list(row) for row in self.tiles],
                    counts={color: self.count(color) for color in COLOR_NAMES})

    def status_text(self):
        lines = [f"ATS 距离：{self.distance:+d} · 双方伤害 ×{self.damage_multiplier:.2f}",
                 "光色格子（4×5，彩色计入每种颜色）："]
        lines.extend(" ".join(COLOR_NAMES[color] for color in row) for row in self.tiles)
        lines.append(" / ".join(f"{COLOR_NAMES[color]} {self.count(color)}" for color in COLORS))
        return "\n".join(lines)


def initialize_battle(game_state, seed=None):
    from data.ats.registry import NAVIGATOR_ID
    run = getattr(game_state, "run_state", None)
    if getattr(run, "content_mode", None) == "ats" or game_state.character_id == NAVIGATOR_ID:
        game_state.ats = AtsBattleState(rng=random.Random(seed))


def scale_damage(game_state, source, target, amount, damage_kind="attack"):
    ats = getattr(game_state, "ats", None)
    player = getattr(game_state, "player", None)
    if ats is None or damage_kind in HP_LOSS_KINDS or source is target:
        return int(amount)
    # 只改变双方互相造成的伤害；扣血代价、同阵营效果不受距离影响。
    enemies = getattr(game_state, "enemies", ())
    if ((source is player and any(target is enemy for enemy in enemies))
            or (target is player and any(source is enemy for enemy in enemies))):
        return max(0, int(amount) * (100 + 5 * ats.distance) // 100)
    return int(amount)
