const assert = require('node:assert/strict');
const {shuffle, makeRound, answer, stats, search} = require('./core.js');
const bank = Array.from({length: 75}, (_, id) => ({id, stem: `题目 ${id}`, options: ['甲', '乙', '丙', '丁'], answer: id % 4}));
const orders = new Set();
for (let trial = 0; trial < 100; trial++) {
  const round = makeRound(bank, 50);
  assert.equal(round.length, 50);
  assert.equal(new Set(round.map(item => item.question.id)).size, 50);
  for (const item of round) {
    assert.deepEqual([...item.order].sort(), [0, 1, 2, 3]);
    orders.add(item.order.join());
    const order = [...item.order];
    assert.equal(answer(item, item.question.answer), true);
    assert.equal(answer(item, (item.question.answer + 1) % 4), false);
    assert.deepEqual(item.order, order);
  }
  assert.deepEqual(stats(round), {correct: 50, wrong: 0, unanswered: 0});
}
assert(orders.size > 1);
assert.equal(makeRound(bank.slice(0, 40), 50).length, 40);
const mixed = makeRound(bank.slice(0, 3));
answer(mixed[0], mixed[0].question.answer);
answer(mixed[1], (mixed[1].question.answer + 1) % 4);
assert.deepEqual(stats(mixed), {correct: 1, wrong: 1, unanswered: 1});
assert.equal(search(bank, '题目 甲').length, 75);
assert.equal(search(bank, '无匹配').length, 0);
assert.equal(search([{stem: '示例', options: ['甲'], categories: ['建交与伙伴关系周年'], tags: ['填空识记题']}], '建交 填空').length, 1);
assert.equal(makeRound(bank)[0].selected, null);
assert.deepEqual(bank[0].options, ['甲', '乙', '丙', '丁']);
assert.deepEqual(shuffle([0, 1], () => 0), [1, 0]);
console.log('PASS: sampling, answer identity, locking, statistics, search and fresh rounds');
