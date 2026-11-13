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
  function makeRound(questions, limit = questions.length, ordered = false) {
    return (ordered ? [...questions] : shuffle(questions)).slice(0, limit).map(question => ({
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
  function createHistory(storage, onError = () => {}) {
    const key = 'private-quiz-mistakes-v1';
    let counts = Object.create(null);
    let available = true;
    function refresh() {
      if (!available) return;
      try {
        const raw = JSON.parse(storage.getItem(key) || '{}');
        if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw new Error('Invalid history');
        counts = Object.fromEntries(Object.entries(raw).filter(([, n]) => Number.isSafeInteger(n) && n > 0));
      } catch (error) { available = false; onError(error); }
    }
    refresh();
    const count = q => counts[q.storageKey] || 0;
    function record(q) {
      refresh();
      counts[q.storageKey] = Math.min(Number.MAX_SAFE_INTEGER, count(q) + 1);
      if (available) {
        try { storage.setItem(key, JSON.stringify(counts)); } catch (error) { available = false; onError(error); }
      }
    }
    function sorted(questions, ascending = false) {
      return [...questions].sort((a, b) => (ascending ? 1 : -1) * (count(a) - count(b)) || a.id - b.id);
    }
    return {count, record, sorted, refresh, key};
  }
  const api = {shuffle, makeRound, answer, stats, search, createHistory};
  if (typeof module !== 'undefined') module.exports = api;
  else root.QuizCore = api;
})(globalThis);
