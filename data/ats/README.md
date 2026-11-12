# ATS · Alchemy the Spire 基础框架

ATS 与「纯原作」「引入私货」平级，通过网页原有小开关或 `/card mode ats` 选择。未选 ATS 时，ATS 角色和卡牌不会进入原作或私货流程。新 Run 固定模块、光灵名单与数量；会话之间互不影响。当前只接入单人 Run。

## 内容目录

- `data/ats/aurorians.py`：光灵模板、角色库；每名光灵计划 3–6 张卡。
- `data/ats/cards.py`：ATS 卡牌工厂表、空裔初始牌；空裔公共卡计划 20–30 张。
- `data/ats/registry.py`：统一入口、名单验证和初始牌组组装。
- `data/ats/navigator.py`：空裔角色配置；生命 80、能量 3、金币 99 是待调整的框架默认值。
- `app/ats_setup.py`：开局选人和网页选人数据。
- `game/ats/state.py`：距离、战斗初始化、伤害乘算。
- `game/ats/board.py`：4×5 光色格子、计数、转换与显式刷新。
- `game/ats/effects.py`：卡牌与遗物可复用的格子/距离效果。
- `tests/ats/test_framework.py`：隔离、选人、卡池、伤害及回合回归测试；测试内容不会注册到正式游戏。

具体光灵、空裔基础卡和初始打防留空。没有原作打防兜底，也不生成占位光灵；名单或初始牌组未配置完成时提示原因，不创建空牌组 Run。

## 填充方式

1. 在 `aurorians.py` 注册 `AurorianTemplate`，ID 形式为 `aurorian.ats.<name>`；`starting_deck_ids` 决定选中该光灵对初始牌组的贡献，同一 ID 可以重复表示多张。
2. 在 `cards.py` 注册零参数卡牌工厂，卡牌 ID 为 `card.ats.<name>`。`owner_character_id` 使用对应光灵 ID，空裔公共卡使用 `character.ats.navigator`。可将具体工厂继续拆为本目录下的子模块，再汇入 `ATS_CARD_REGISTRY`。
3. 普通卡使用 `common/uncommon/rare`，初始牌使用 `starting`，衍生/状态牌按原引擎分类。奖励和商店自动读取注册表，无须再维护另一张奖励名单；升级沿用 `data/card/upgrade_rules.py` 的接口。

普通奖励与商店有所属卡池始终为：**本局选中的光灵卡 + 空裔公共卡**。空裔公共卡同样需要符合奖励稀有度，初始打防不会误入奖励池。商店无所属卡沿用原作池；显式无色奖励同理。棱镜碎片和空池兜底不会放入未选光灵或其他模式的有色卡。变化卡牌也使用本局 ATS 池。

遗物、药水、怪物遭遇、事件和地图继续走原作流程与过滤规则。

## 开局命令

```text
/card mode original
/card mode private
/card mode ats
/card ats list
/card ats count 10
/card ats select aurorian.ats.<id1> aurorian.ats.<id2> ...
/card ats random
/card ats clear
/card new
```

默认选 10 名，也可配置其他正整数。网页支持逐个选择和随机选择。旧 `/card private on/off` 分别切换至 private/original。开局后模块、名单与数量均锁定。

## 战斗规则与扩展接口

- 每场距离归零，夹在 `[-5, 5]`。从第二个玩家回合开始，每回合向 0 移动 1；敌人行动期间使用当前回合的距离。
- 双方互相造成的伤害，在格挡结算前乘 `(100 + 5 × 距离) / 100` 并向下取整。`-5/+5` 对应 `0.75/1.25`。扣血代价及自身扣血不受影响。标准手牌伤害预览、敌人意图使用同一倍率。
- 格子为 **4 行 × 5 列**，只在战斗开始时自动生成红/蓝/绿/黄。回合切换不刷新；之后仅卡牌或遗物改变。显式随机刷新也不会生成彩色。
- 彩色分别计入红、蓝、绿、黄的数量；统计彩色本身时每格只计一次。
- 战斗对象的 `battle.ats` 提供 `set_distance`、`move_distance`、`count`、`set_tile`、`convert_tiles`、`refresh_tiles`。格子坐标从 0 开始。转换只替换精确匹配的颜色，不把彩色隐式消耗掉。遗物可在原事件钩子中调用这些接口。

卡牌效果示例（仅接口，非已注册卡牌）：

```python
{"op": "ats_distance", "amount": -2}  # 向负方向移动，set=True 时直接设置
{"op": "ats_set_tile", "row": 0, "column": 1, "color": "rainbow"}
{"op": "ats_convert_tiles", "from": "red", "to": "blue"}
{"op": "ats_refresh_tiles"}  # 卡牌明确要求时刷新
{"op": "deal_damage", "target": "selected_enemy",
 "amount": {"base": 2, "ats_color": "red", "ats_multiplier": 3,
            "modifier_profile": "attack_damage"}}
```

最后一个例子为 `2 + 红格数量 × 3` 的攻击，随后使用原引擎的力量等修正及距离倍率。`ats_multiplier_var` 可从 `card_vars` 读取每格加成。
