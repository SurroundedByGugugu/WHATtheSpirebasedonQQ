(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const bank = window.QUIZ_BANK;
  if (!Array.isArray(bank) || !bank.length || !window.QuizCore) {
    $('bank-status').textContent = '题库加载失败，请刷新页面重试。';
    return;
  }
  const {makeRound, answer, stats, search, createHistory} = window.QuizCore;
  // Access can itself throw when storage is blocked by browser privacy settings.
  let storage;
  try { storage = window.localStorage; } catch (_) { storage = null; }
  const history = createHistory(storage, () => {
    $('history-status').textContent = '浏览器存储不可用或记录损坏，当前答错次数仅暂存在本页，刷新后可能丢失。';
  });
  let round = [], position = 0, title = '';
  $('bank-status').textContent = `当前题库 ${bank.length} 题 · 单选 · 无解析`;
  const available = new Set(bank.flatMap(q => q.categories));
  const categories = [...new Set([...(window.QUIZ_CATEGORIES || []), ...available])].filter(category => available.has(category));
  for (const category of categories) {
    const option = document.createElement('option');
    option.value = category;
    option.textContent = `${category}（${bank.filter(q => q.categories.includes(category)).length}）`;
    $('category').append(option);
  }
  for (const id of ['random', 'category', 'by-category', 'search']) $(id).disabled = false;
  function start(questions, name, limit, initialId, ordered = false) {
    round = makeRound(questions, limit, ordered);
    if (!round.length) return;
    position = initialId == null ? 0 : Math.max(0, round.findIndex(item => item.question.id === initialId));
    title = name;
    $('practice').hidden = false;
    $('summary').hidden = true;
    render(true);
    $('practice').scrollIntoView({behavior: 'smooth', block: 'start'});
  }
  function showSummary() {
    const s = stats(round);
    $('summary').hidden = false;
    $('summary').textContent = `本轮 ${round.length} 题：答对 ${s.correct}，答错 ${s.wrong}，未答 ${s.unanswered}。${s.unanswered ? '可以继续答题。' : '本轮已完成，可回看或重新开始。'}`;
  }
  function render(focus = false) {
    const item = round[position], q = item.question, answered = item.selected !== null;
    $('round-title').textContent = title;
    $('position').textContent = `${position + 1} / ${round.length}`;
    $('question').textContent = q.stem;
    $('tags').textContent = `原题号 ${q.id} · ${[...q.categories, ...(q.tags || [])].join(' / ')}`;
    $('wrong-count').textContent = `累计答错 ${history.count(q)} 次`;
    $('options').replaceChildren();
    item.order.forEach((originalIndex, displayIndex) => {
      const button = document.createElement('button');
      const correct = originalIndex === q.answer, chosen = originalIndex === item.selected;
      button.className = 'option' + (answered && correct ? ' correct' : '') + (chosen && !correct ? ' wrong' : '');
      button.textContent = `${'ABCD'[displayIndex]}. ${q.options[originalIndex]}${answered && correct ? ' ✓ 正确答案' : chosen ? ' × 你的选择' : ''}`;
      button.disabled = answered;
      button.onclick = () => {
        if (answer(item, originalIndex) && originalIndex !== q.answer) history.record(q);
        renderMistakes();
        render();
      };
      $('options').append(button);
    });
    $('feedback').textContent = !answered ? '请选择一个答案。' : item.selected === q.answer ? '✓ 回答正确' : `× 回答错误，正确答案是 ${'ABCD'[item.order.indexOf(q.answer)]}。`;
    $('feedback').className = !answered ? 'muted' : item.selected === q.answer ? 'correct-text' : 'wrong-text';
    $('previous').disabled = position === 0;
    $('next').disabled = position === round.length - 1;
    const s = stats(round);
    $('progress').textContent = `已答 ${round.length - s.unanswered} / ${round.length} · 答对 ${s.correct}`;
    $('numbers').replaceChildren();
    round.forEach((entry, index) => {
      const result = entry.selected === null ? '' : entry.selected === entry.question.answer ? 'correct' : 'wrong';
      const button = document.createElement('button');
      button.className = result;
      button.textContent = `${index + 1}${result === 'correct' ? ' ✓' : result === 'wrong' ? ' ×' : ''}`;
      button.setAttribute('aria-label', `第 ${index + 1} 题，${result === 'correct' ? '答对' : result === 'wrong' ? '答错' : '未答'}`);
      if (index === position) button.setAttribute('aria-current', 'true');
      button.onclick = () => { position = index; render(true); };
      $('numbers').append(button);
    });
    if (!s.unanswered || !$('summary').hidden) showSummary();
    if (focus) $('question').focus({preventScroll: true});
  }
  $('random').onclick = () => start(bank, '随机 50' + (bank.length < 50 ? ` · 当前共 ${bank.length} 题` : ''), 50);
  $('by-category').onclick = () => start(bank.filter(q => q.categories.includes($('category').value)), $('category').value);
  $('previous').onclick = () => { if (position > 0) { position--; render(true); } };
  $('next').onclick = () => { if (position < round.length - 1) { position++; render(true); } };
  $('finish').onclick = showSummary;
  function mistakeQuestions() {
    return history.sorted(bank.filter(q => history.count(q) > 0), $('mistake-sort').value === 'asc');
  }
  function renderMistakes() {
    const questions = mistakeQuestions();
    $('mistake-count').textContent = questions.length ? `共 ${questions.length} 道错题；点击题目按当前排序开始练习。` : '暂时没有错题记录。';
    $('practice-mistakes').disabled = !questions.length;
    $('mistakes').replaceChildren();
    for (const q of questions) {
      const button = document.createElement('button');
      button.textContent = `答错 ${history.count(q)} 次 · 原题 ${q.id} · ${q.stem}`;
      button.onclick = () => start(mistakeQuestions(), '错题练习', undefined, q.id, true);
      $('mistakes').append(button);
    }
  }
  $('mistake-sort').onchange = renderMistakes;
  $('practice-mistakes').onclick = () => start(mistakeQuestions(), '错题练习', undefined, undefined, true);
  window.addEventListener('storage', event => {
    if (event.key === history.key || event.key === null) {
      history.refresh(); renderMistakes(); if (round.length) render();
    }
  });
  renderMistakes();
  $('search').oninput = () => {
    const query = $('search').value.trim();
    $('search-results').hidden = !query;
    $('results').replaceChildren();
    if (!query) return;
    const found = search(bank, query);
    $('search-count').textContent = `找到 ${found.length} 题。点击题目开始练习搜索结果，将清空当前轮次。`;
    for (const q of found) {
      const button = document.createElement('button');
      button.textContent = `${q.id}. ${q.stem}`;
      button.onclick = () => start(found, `搜索：${query}`, undefined, q.id);
      $('results').append(button);
    }
  };
})();
