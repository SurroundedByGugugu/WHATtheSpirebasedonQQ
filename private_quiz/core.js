/* Answer identity always refers to the original option, never its display letter. */
(function (root) {
  function shuffle(items, random = Math.random) {
    const copy = [...items];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }
  function makeRound(questions, limit = questions.length) {
    return shuffle(questions).slice(0, limit).map(question => ({
      question, order: shuffle([0, 1, 2, 3]), selected: null,
    }));
  }
  function answer(item, originalIndex) {
    if (item.selected !== null || !item.order.includes(originalIndex)) return false;
    item.selected = originalIndex;
    return true;
  }
  function stats(round) {
    const correct = round.filter(item => item.selected === item.question.answer).length;
    const unanswered = round.filter(item => item.selected === null).length;
    return {correct, wrong: round.length - correct - unanswered, unanswered};
  }
  function search(bank, query) {
    const words = query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    return bank.filter(q => words.every(word => [q.stem, ...q.options, ...(q.categories || []), ...(q.tags || [])].join('\n').toLocaleLowerCase().includes(word)));
  }
  const api = {shuffle, makeRound, answer, stats, search};
  if (typeof module !== 'undefined') module.exports = api;
  else root.QuizCore = api;
})(globalThis);
