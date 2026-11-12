"""光灵库：每名光灵计划 3–6 张卡，待填充。"""
from dataclasses import dataclass


@dataclass(frozen=True)
class AurorianTemplate:
    aurorian_id: str  # aurorian.ats.<name>；也用作卡牌 owner_character_id
    name: str
    description: str = ""
    starting_deck_ids: tuple[str, ...] = ()  # 选中后加入初始牌组，可重复 ID


AURORIAN_REGISTRY: dict[str, AurorianTemplate] = {}
