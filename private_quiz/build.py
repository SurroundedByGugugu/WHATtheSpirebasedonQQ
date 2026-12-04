"""Validate the text bank and emit standalone, versioned quiz assets."""
from pathlib import Path
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent


def parse_questions(text):
    text = text.lstrip('\ufeff').strip()
    starts = list(re.finditer(r'(?m)^(\d+)[.、．]\s*', text))
    if not starts or text[:starts[0].start()].strip():
        raise ValueError('题库必须以数字题号开头')
    questions, ids = [], set()
    for index, start in enumerate(starts):
        number = int(start[1])
        if number in ids:
            raise ValueError(f'题号 {number} 重复')
        ids.add(number)
        block = text[start.end():starts[index + 1].start() if index + 1 < len(starts) else len(text)].strip()
        answer = re.search(r'\n正确答案[：:]\s*([ABCD])\s*$', block)
        if not answer:
            raise ValueError(f'第 {number} 题缺少有效的单选答案')
        body = block[:answer.start()]
        options = list(re.finditer(r'(?m)^([ABCD])[.、．]\s*', body))
        if [m[1] for m in options] != list('ABCD'):
            raise ValueError(f'第 {number} 题必须按 A、B、C、D 提供四个选项')
        stem = body[:options[0].start()].strip()
        choices = [body[m.end():options[i + 1].start() if i < 3 else len(body)].strip()
                   for i, m in enumerate(options)]
        if not stem or not all(choices):
            raise ValueError(f'第 {number} 题题干或选项为空')
        questions.append(dict(id=number, stem=stem, options=choices, answer='ABCD'.index(answer[1])))
    return questions


def load_bank():
    questions = parse_questions((HERE / 'questions.txt').read_text(encoding='utf-8-sig'))
    config = json.loads((HERE / 'categories.json').read_text(encoding='utf-8'))
    for question in questions:
        key = str(question['id'])
        if 'stem_sha256' in config:
            digest = hashlib.sha256(question['stem'].encode()).hexdigest()
            if config['stem_sha256'].get(key) != digest or key not in config['overrides']:
                raise ValueError(f'第 {key} 题新增或题干变更，请复核分类后更新 categories.json')
        question['categories'] = config['overrides'].get(str(question['id'])) or [
            rule['name'] for rule in config['rules']
            if any(word in question['stem'] for word in rule['keywords'])
        ] or ['其他时政']
        stem = question['stem']
        identity = [stem, sorted(question['options']), question['options'][question['answer']]]
        question['storageKey'] = str(question['id']) + ':' + hashlib.sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest()[:24]
        if re.search(r'几项|几条', stem):
            kind = '判断计数题'
        elif re.search(r'错误|不属于|不包括|不符合|不在该|均不|不包含', stem):
            kind = '选非题'
        elif re.search(r'正确|表明|意味着', stem):
            kind = '表述判断题'
        else:
            kind = '填空识记题'
        topics = {
            '十五五': ['十五五'], '十四五': ['十四五'],
            '人工智能': ['人工智能', 'AI', '大模型', '机器人'],
            '数字经济': ['数字经济', '数字贸易', '互联网', '物联网'],
            '核电': ['核电', '华龙一号'], '风电': ['风电', '风机'],
            '油气': ['油田', '气田', '石油', '天然气', 'LNG'],
            '电网': ['电网', '输电', '输变电', '换流站', '变压器'],
            '绿色低碳': ['低碳', '碳达峰', '碳中和', '零碳', '碳排放'],
            '粮食农业': ['粮食', '小麦', '水稻', '大豆', '农业', '早稻'],
            '进出口': ['进出口', '外贸'], 'GDP': ['GDP', '生产总值'],
            '物价指数': ['CPI', '消费价格'], 'PMI': ['PMI', '采购经理指数'],
            'APEC': ['APEC', '亚太经合组织', '亚太经济合作组织'],
            '两岸交流': ['两岸', '国共', '国民党', '津台'],
            '联合国': ['联合国'], '中美关系': ['中美', '美国总统'],
            '中俄关系': ['中俄', '俄罗斯总统'], '求是文章': ['求是'],
            '长征火箭': ['长征四', '长征六', '长征七', '长征八', '长征十二'],
            '商业航天': ['商业航天', '捷龙', '力箭', '朱雀'],
            '载人航天': ['航天员', '神舟', '天舟', '空间站'],
            '月球探测': ['月球', '月背', '嫦娥'],
            '大型邮轮': ['邮轮'], '盾构隧道': ['盾构', '隧道'],
            '奥运赛事': ['奥运', '冬奥', '残奥'], '世界杯': ['世界杯'],
            '诺贝尔奖': ['诺贝尔'], '知识产权': ['专利', '知识产权', '版权', '商标'],
        }
        question['tags'] = [kind] + [tag for tag, words in topics.items() if any(word in stem for word in words)]
    return questions


def build_assets():
    bank = load_bank()
    sources = {name: (HERE / name).read_text(encoding='utf-8')
               for name in ('index.html', 'style.css', 'app.js', 'core.js', 'ports.js')}
    config = json.loads((HERE / 'categories.json').read_text(encoding='utf-8'))
    sources['bank.js'] = ('window.QUIZ_BANK = ' + json.dumps(bank, ensure_ascii=False) + ';\n'
                          + 'window.QUIZ_CATEGORIES = ' + json.dumps(config.get('category_order', []), ensure_ascii=False) + ';\n')
    version = hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()[:16]
    assets = {}
    html = sources.pop('index.html')
    for name, content in sources.items():
        stem, ext = name.rsplit('.', 1)
        filename = f'{stem}.{version}.{ext}'
        html = html.replace('./' + name, './' + filename)
        assets['private-quiz/' + filename] = content
    assets['private-quiz/index.html'] = html
    return assets
