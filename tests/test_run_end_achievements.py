from types import SimpleNamespace

import pytest

from game.run_engine import check_run_failed_by_hp, complete_current_node
from game.run_state import RunState


@pytest.mark.parametrize("ending", [check_run_failed_by_hp, complete_current_node])
@pytest.mark.parametrize("cards, expected", [
    ([("attack", True), ("curse", False)], True),
    ([("attack", True), ("skill", False)], False),
    ([("curse", False)], False),
    ([], False),
])
def test_apotheosis_at_run_end(ending, cards, expected):
    run = RunState("session", "character", hp=int(ending is complete_current_node))
    run.master_deck = [SimpleNamespace(card_type=kind, upgraded=upgraded)
                       for kind, upgraded in cards]
    reply = ending(run)
    assert ("我已神化" in reply) == expected
    assert ("我已神化" in run.achievements) == expected
