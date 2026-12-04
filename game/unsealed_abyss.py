"""解封的深渊：领域选择与战斗中的逸散凝结。"""
from data.card.AAAregistry import create_card
from data.card.upgrade_rules import upgrade_card
from game.constants import KEYWORD_INNATE, KEYWORD_RETAIN, KEYWORD_EXHAUST

DOMAIN_IDS = ('card.crystal_zone', 'card.shade_zone')
ALL_DOMAIN_IDS = DOMAIN_IDS + ('card.fire_zone',)
SPECIAL = 'unsealed_abyss_domain'


def special_domain(card_id):
    card = upgrade_card(create_card(card_id))
    for keyword in (KEYWORD_INNATE, KEYWORD_RETAIN, KEYWORD_EXHAUST):
        if keyword not in card.keywords:
            card.keywords.append(keyword)
    card.card_vars[SPECIAL] = 1
    card.description += '首次打出时将逸散凝结加入手牌，本场战斗手牌上限 +1；之后打出时从消耗堆回收逸散凝结。'
    return card


def start_selection(run):
    deck = run.master_deck
    # 新开局用初始牌标记定位；旧存档按牌组顺序兼容。
    target = next((i for i, c in enumerate(deck) if c.card_id == DOMAIN_IDS[0]
                   and c.card_vars.get('starting_crystal_zone')), None)
    if target is None:
        for card_id in DOMAIN_IDS:
            target = next((i for i, c in enumerate(deck) if c.card_id == card_id), None)
            if target is not None:
                break
    run.pending_unsealed_abyss = {'stage': 'choose', 'target': target}
    return [format_selection(run)]


def removal_candidates(run):
    protected = run.pending_unsealed_abyss.get('protected_uid')
    return [(i, c) for i, c in enumerate(run.master_deck)
            if c.card_id in ALL_DOMAIN_IDS and getattr(c, '_master_deck_uid', None) != protected]


def selection_options(run):
    pending = getattr(run, 'pending_unsealed_abyss', None)
    if not pending:
        return []
    if pending['stage'] == 'choose':
        return [(special_domain(cid).summary_text(), str(i)) for i, cid in enumerate(DOMAIN_IDS)]
    return [(c.summary_text(), str(i)) for i, (_, c) in enumerate(removal_candidates(run))] + [('保留其余领域，完成', 'skip')]


def format_selection(run):
    if not getattr(run, 'pending_unsealed_abyss', None):
        return '当前没有解封的深渊选择。'
    title = '选择特殊领域' if run.pending_unsealed_abyss['stage'] == 'choose' else '可逐张删除其余领域，也可以不删'
    return '\n'.join(['=== 解封的深渊：{} ==='.format(title)] +
                     ['[{}] {}（/card abyss_domain {}）'.format(value, label, value)
                      for label, value in selection_options(run)])


def choose(run, value):
    pending = getattr(run, 'pending_unsealed_abyss', None)
    if not pending:
        return format_selection(run)
    if pending['stage'] == 'remove' and value in ('skip', '-1'):
        run.pending_unsealed_abyss = None
        return '已保留其余领域，解封的深渊选择完成。'
    try:
        index = int(value)
    except ValueError:
        return '请选择有效编号。'
    if pending['stage'] == 'choose':
        if index not in (0, 1):
            return '请选择 0 或 1。'
        from game.relic_logic.run_relic_utils import ensure_card_master_uid, add_card_to_master_deck_with_relics
        card = special_domain(DOMAIN_IDS[index])
        target = pending['target']
        logs = []
        if target is None:
            logs.extend(add_card_to_master_deck_with_relics(run, card, source='解封的深渊', apply_gain_preview=False))
        else:
            old = run.master_deck[target]
            ensure_card_master_uid(run, old)
            card._master_deck_uid = old._master_deck_uid
            from game.relic_logic.bottle_utils import copy_bottled_flags
            copy_bottled_flags(old, card)
            run.master_deck[target] = card
        ensure_card_master_uid(run, card)
        run.pending_unsealed_abyss = {'stage': 'remove', 'protected_uid': card._master_deck_uid}
        logs.append('获得特殊的【{}】：固有、保留、消耗。'.format(card.name))
    else:
        candidates = removal_candidates(run)
        if not 0 <= index < len(candidates):
            return '领域编号无效。'
        from game.deck_utils import remove_card_from_master_deck
        _, logs = remove_card_from_master_deck(run, candidates[index][0], reason='unsealed_abyss')
    if removal_candidates(run):
        logs.append(format_selection(run))
    else:
        run.pending_unsealed_abyss = None
        logs.append('解封的深渊选择完成。')
    return '\n'.join(logs)


def after_domain_play(state, card):
    if card is None or not card.card_vars.get(SPECIAL):
        return []
    player = state.player
    if not getattr(state, 'unsealed_abyss_dissipation_created', False):
        state.unsealed_abyss_dissipation_created = True
        player.max_hand_size += 1
        new_card = create_card('card.dissipating_condensation')
        new_card.temporary = new_card.created_in_battle = True
        player.hand.append(new_card)
        return ['【解封的深渊】本场战斗手牌上限 +1，将【逸散凝结】加入手牌。']
    for i, item in enumerate(player.exhaust_pile):
        if item.card_id == 'card.dissipating_condensation':
            player.hand.append(player.exhaust_pile.pop(i))
            return ['【解封的深渊】将【逸散凝结】从消耗堆回收到手牌。']
    return []


def dissipate(state):
    state.active_zone = None
    player = state.player
    recovered = [c for c in player.exhaust_pile if c.card_id in ALL_DOMAIN_IDS]
    player.exhaust_pile[:] = [c for c in player.exhaust_pile if c.card_id not in ALL_DOMAIN_IDS]
    player.draw_pile.extend(recovered)
    return ['解除当前 Zone，将消耗堆中的 {} 张领域放回抽牌堆。'.format(len(recovered))]
