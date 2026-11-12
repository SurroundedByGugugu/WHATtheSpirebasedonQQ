"""ATS 开局选人；独立于整局 Run，确认开局后复制并锁定。"""
import random

from data.ats.registry import AURORIAN_REGISTRY, DEFAULT_AURORIAN_COUNT, build_starting_deck


ATS_CHARACTER_CHOICES = [{"index": 0, "character_id": "character.ats.navigator", "name": "空裔"}]

def setup_for(service, session_id):
    return service.ats_setups.setdefault(session_id, {"count": DEFAULT_AURORIAN_COUNT, "ids": ()})


def setup_view(service, session_id):
    setup = setup_for(service, session_id)
    run = service.get_run(session_id)
    locked = bool(run and not run.run_over)
    if locked and run.content_mode == "ats":
        setup = {"count": run.ats_aurorian_count, "ids": run.ats_aurorian_ids}
    try:
        build_starting_deck(setup["ids"], setup["count"])
        reason = ""
    except ValueError as exc:
        reason = str(exc)
    return dict(count=setup["count"], selected=list(setup["ids"]), locked=locked,
                ready=not reason, reason=reason,
                aurorians=[dict(id=item.aurorian_id, name=item.name, description=item.description)
                           for item in AURORIAN_REGISTRY.values()])


def handle_setup_command(service, session_id, parts):
    from data.content_gate import get_content_mode
    if get_content_mode(session_id) != "ats":
        return "请先使用 /card mode ats 切换到 ATS 模块。"
    setup = setup_for(service, session_id)
    action = parts[2].lower() if len(parts) > 2 else "status"
    if action in ("status", "list", "查看"):
        view = setup_view(service, session_id)
        lines = [f"ATS 光灵角色库：已选 {len(view['selected'])}/{view['count']} 名。"]
        lines.extend(f"{'[已选]' if item['id'] in view['selected'] else '[未选]'} {item['name']} · {item['id']}"
                     for item in view["aurorians"])
        lines.append(view["reason"] or "选人及初始牌组配置完成，可使用 /card new 开局。")
        return "\n".join(lines)
    run = service.get_run(session_id)
    if run and not run.run_over:
        return "本局光灵名单和数量已固定，结束本局后可修改。"
    try:
        if action == "count" and len(parts) == 4:
            count = int(parts[3])
            if count < 1:
                raise ValueError("光灵数量必须为正整数。")
            setup["count"] = count
        elif action == "select":
            ids = tuple(parts[3:])
            if len(ids) != len(set(ids)):
                raise ValueError("光灵名单不能重复。")
            if any(item not in AURORIAN_REGISTRY for item in ids):
                raise ValueError("名单中有未注册的光灵。")
            setup["ids"] = ids
        elif action == "toggle" and len(parts) == 4:
            item = parts[3]
            if item not in AURORIAN_REGISTRY:
                raise ValueError("该光灵尚未注册。")
            ids = list(setup["ids"])
            if item in ids:
                ids.remove(item)
            else:
                if len(ids) >= setup["count"]:
                    raise ValueError("已达到本局光灵数量，请先取消一名或调整数量。")
                ids.append(item)
            setup["ids"] = tuple(ids)
        elif action == "random":
            if len(AURORIAN_REGISTRY) < setup["count"]:
                raise ValueError("角色库数量不足，待填充后才能随机选择。")
            setup["ids"] = tuple(random.sample(list(AURORIAN_REGISTRY), setup["count"]))
        elif action == "clear":
            setup["ids"] = ()
        else:
            return "用法：/card ats [list|count 数量|select 光灵ID...|toggle 光灵ID|random|clear]"
    except ValueError as exc:
        return str(exc)
    return handle_setup_command(service, session_id, ["/card", "ats", "status"])
