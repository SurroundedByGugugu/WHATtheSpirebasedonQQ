from app.game_service import GameService
from data.relic.AAAregistry import create_relic
from web.bridge import run_selection


def test_orrery_groups_resolve_as_independent_card_rewards():
    service = GameService()

    def send(command):
        return service.handle_message('test-orrery', 'user', '/card ' + command)

    send('new 0')
    run = service.get_run('test-orrery')
    for relic in ('ceramic_fish', 'question_card', 'orrery'):
        item = create_relic('relic.' + relic)
        run.relics.append(item)
        item.on_obtained(run)
    assert [len(cards) for cards in run.pending_orrery_groups] == [4] * 5
    deck, gold, max_hp = len(run.master_deck), run.gold, run.max_hp
    send('orrery open 0')
    send('bowl')
    assert run.pending_orrery_results[0] == 'pending'
    assert '/card bowl' not in [o['command'] for o in run_selection(run)['options']]
    run.relics.append(create_relic('relic.singing_bowl'))
    assert '/card bowl' in [o['command'] for o in run_selection(run)['options']]
    send('bowl')
    send('bowl')
    assert run.max_hp == max_hp + 2
    assert (len(run.master_deck), run.gold) == (deck, gold)
    send('orrery open 1')
    send('orrery 0')
    assert (len(run.master_deck), run.gold) == (deck + 1, gold + 9)
    for index in (2, 3, 4):
        send(f'orrery open {index}')
        send('orrery skip')
    assert not run.pending_orrery_selection
    assert run.reward_stats['card_reward_offered'] == 5
    assert run.reward_stats['card_reward_taken'] == 2
    assert run.reward_stats['card_reward_skipped'] == 3
