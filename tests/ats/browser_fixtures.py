"""离线 UI 回归数据；测试进程退出即丢弃注册内容。"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from web import bridge
from data.ats.registry import AURORIAN_REGISTRY, AurorianTemplate
from data.card.AAAregistry import CARD_REGISTRY, create_card

responses = {}
for command in ("", "/card mode original", "/card mode ats"):
    responses[command] = json.loads(bridge.dispatch(command))

for i in range(10):
    owner = f"aurorian.ats.ui_{i}"
    card_id = f"card.ats.ui_{i}"

    def factory(owner=owner, card_id=card_id):
        card = create_card("card.strike")
        card.card_id, card.owner_character_id, card.name = card_id, owner, "UI 测试牌"
        return card

    CARD_REGISTRY[card_id] = factory
    AURORIAN_REGISTRY[owner] = AurorianTemplate(owner, f"界面测试光灵{i + 1}", starting_deck_ids=(card_id,))

responses["/card ats list"] = json.loads(bridge.dispatch("/card ats list"))
for i in range(10):
    command = f"/card ats toggle aurorian.ats.ui_{i}"
    responses[command] = json.loads(bridge.dispatch(command))
for command in ("/card new 0", "/card testroom battle"):
    responses[command] = json.loads(bridge.dispatch(command))
battle = bridge.service.get_run(bridge.SESSION).current_battle
battle.ats.set_distance(5)
battle.ats.set_tile(0, 0, "rainbow")
responses["/card view"] = json.loads(bridge.dispatch("/card view"))
responses["/card end"] = json.loads(bridge.dispatch("/card end"))
for result in responses.values():
    result.pop("compendium", None)
print(json.dumps(responses, ensure_ascii=False))
