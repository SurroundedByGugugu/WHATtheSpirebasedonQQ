(() => {
  'use strict';

  // Each prompt specifies the endpoint or version when it affects the answer.
  const questions = [
    ['FTP（控制连接）', 21, 'TCP'],
    ['FTP-DATA（主动模式数据连接）', 20, 'TCP'],
    ['SSH', 22, 'TCP'],
    ['Telnet', 23, 'TCP'],
    ['SMTP（邮件服务器间传输）', 25, 'TCP'],
    ['DNS（传统域名解析，传输层任选一种）', 53, 'UDP', 'TCP'],
    ['DHCP（IPv4 服务端）', 67, 'UDP'],
    ['DHCP（IPv4 客户端）', 68, 'UDP'],
    ['TFTP（初始请求）', 69, 'UDP'],
    ['HTTP（明文 HTTP/1.x）', 80, 'TCP'],
    ['POP3', 110, 'TCP'],
    ['NTP', 123, 'UDP'],
    ['IMAP', 143, 'TCP'],
    ['SNMP（常规查询）', 161, 'UDP'],
    ['SNMP Trap（通知接收端）', 162, 'UDP'],
    ['BGP', 179, 'TCP'],
    ['HTTPS（HTTP/1.1 或 HTTP/2）', 443, 'TCP'],
    ['HTTPS（HTTP/3）', 443, 'UDP'],
    ['RIP（IPv4）', 520, 'UDP'],
  ];
  const form = document.getElementById('port-form');
  const fields = document.getElementById('port-fields');
  const prompt = document.getElementById('port-question');
  const result = document.getElementById('port-result');
  const check = document.getElementById('port-check');
  const next = document.getElementById('port-next');
  let current;

  function drawQuestion() {
    const candidates = questions.filter(question => question !== current);
    current = candidates[Math.floor(Math.random() * candidates.length)];
    form.reset();
    fields.disabled = false;
    prompt.textContent = current[0];
    result.textContent = '';
    result.className = '';
    check.disabled = false;
    next.hidden = true;
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    if (fields.disabled) return;
    const [, port, ...transports] = current;
    const correct = Number(form.elements.port.value) === port &&
      transports.includes(form.elements.transport.value);
    result.textContent = (correct ? '✓ 回答正确。' : '× 回答错误。') +
      `正确答案：${port}，${transports.join(' 或 ')}。`;
    result.className = correct ? 'correct-text' : 'wrong-text';
    fields.disabled = true;
    check.disabled = true;
    next.hidden = false;
    next.focus({preventScroll: true});
  });
  next.addEventListener('click', () => {
    drawQuestion();
    form.elements.port.focus({preventScroll: true});
  });
  drawQuestion();
})();
