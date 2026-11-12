"""ATS 卡牌表，空裔公共卡计划 20–30 张；不注册占位打击/防御。"""
ATS_CARD_REGISTRY: dict = {}  # card.ats.<name> -> 零参数 CardTemplate 工厂
NAVIGATOR_STARTING_DECK_IDS: tuple[str, ...] = ()
