"""ATS 内容入口。不要用原作打击/防御或虚构光灵填充这些空表。"""
from data.ats.aurorians import AurorianTemplate, AURORIAN_REGISTRY
from data.ats.cards import ATS_CARD_REGISTRY, NAVIGATOR_STARTING_DECK_IDS

NAVIGATOR_ID = "character.ats.navigator"
DEFAULT_AURORIAN_COUNT = 10


def is_ats_id(content_id):
    return ".ats." in str(content_id or "")


def selected_owners(run_state):
    return {NAVIGATOR_ID, *getattr(run_state, "ats_aurorian_ids", ())}


def build_starting_deck(aurorian_ids, count=DEFAULT_AURORIAN_COUNT):
    """验证名单并组装牌组；错误时不创建 Run，也不回退到原作牌组。"""
    from data.card.AAAregistry import CARD_REGISTRY

    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("光灵选择数量必须为正整数。")
    ids = tuple(aurorian_ids)
    if len(ids) != len(set(ids)):
        raise ValueError("光灵名单不能重复。")
    if any(item not in AURORIAN_REGISTRY for item in ids):
        raise ValueError("光灵名单包含未注册的角色。")
    if len(ids) != count:
        raise ValueError(f"ATS 开局需要选择 {count} 名光灵，当前已选 {len(ids)} 名；角色库待填充时无法开局。")
    deck = list(NAVIGATOR_STARTING_DECK_IDS)
    for item in ids:
        deck.extend(AURORIAN_REGISTRY[item].starting_deck_ids)
    if not deck:
        raise ValueError("ATS 初始打防牌组尚未填充，请先配置所选光灵的初始卡牌。")
    owners = {NAVIGATOR_ID, *ids}
    for card_id in deck:
        factory = CARD_REGISTRY.get(card_id)
        if factory is None or not is_ats_id(card_id):
            raise ValueError(f"ATS 初始牌组包含未注册或非 ATS 卡牌：{card_id}")
        if factory().owner_character_id not in owners:
            raise ValueError(f"ATS 初始卡牌不属于空裔或所选光灵：{card_id}")
    return deck
