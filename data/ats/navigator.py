from data.character.base_character import CharacterTemplate
from data.ats.registry import NAVIGATOR_ID


class NavigatorCharacter(CharacterTemplate):
    def __init__(self):
        # 框架默认数值，待角色设计时调整；无占位打防和专属遗物。
        super().__init__(character_id=NAVIGATOR_ID, name="空裔", max_hp=80, max_cost=3)
