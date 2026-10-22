from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from game.node.node_shop import (
    get_card_shop_price, create_colored_card_shop_item,
    create_colorless_card_shop_item,
)


@pytest.mark.parametrize('rarity,colorless,bounds', [
    ('common', False, (45, 55)),
    ('uncommon', False, (68, 82)),
    ('rare', False, (135, 165)),
    ('uncommon', True, (81, 99)),
    ('rare', True, (162, 198)),
])
@pytest.mark.parametrize('upper', [False, True])
def test_card_price_boundaries_and_sale(rarity, colorless, bounds, upper):
    card = SimpleNamespace(quantity=rarity)
    rng = Mock()
    rng.randint.return_value = bounds[int(upper)]
    assert get_card_shop_price(card, rng, colorless=colorless) == bounds[int(upper)]
    rng.randint.assert_called_once_with(*bounds)
    assert get_card_shop_price(card, rng, colorless=colorless, discount=True) == bounds[int(upper)] // 2


@pytest.mark.parametrize('colorless', [False, True])
@pytest.mark.parametrize('requested,actual', [('rare', 'common'), ('common', 'rare')])
def test_fallback_prices_actual_card_rarity(colorless, requested, actual):
    from data.card.AAAregistry import create_card
    card = create_card('card.strike')
    card.quantity = actual
    rng = Mock()
    rng.choice.return_value = card.card_id
    rng.randint.side_effect = lambda low, high: low
    with patch('game.node.node_shop.weighted_choice', return_value=requested), \
         patch('game.node.node_shop.get_card_shop_pool', side_effect=[[], [card.card_id]]), \
         patch('game.node.node_shop.create_card', return_value=card):
        if colorless:
            item = create_colorless_card_shop_item(rng, requested)
        else:
            item = create_colored_card_shop_item(rng, 'character.ironclad', 'attack')
    expected = (81 if actual == 'common' else 162) if colorless else (45 if actual == 'common' else 135)
    assert item.price == expected
    assert item.payload['card'].quantity == actual
