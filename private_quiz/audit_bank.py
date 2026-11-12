"""Write the reviewable classification index, counts and duplicate-stem list."""
from collections import Counter, defaultdict
from pathlib import Path
import re
from build import load_bank

bank = load_bank()
counts = Counter(q['categories'][0] for q in bank)
stems = defaultdict(list)
for q in bank:
    stems[re.sub(r'\s+', '', q['stem'])].append(q['id'])
duplicates = [ids for ids in stems.values() if len(ids) > 1]
lines = ['# 题库分类索引', '', '更新日期：2026-11-12。共 %d 道单选题，%d 个主分类。题干、选项及答案均沿用源 TXT。' % (len(bank), len(counts)), '',
         '每题一个主分类，另附题型和专题标签。专题标签根据题干内容匹配，可在网页搜索框检索。', '', '| 分类 | 题数 |', '| --- | ---: |']
lines += [f'| {name} | {count} |' for name, count in counts.most_common()]
lines += ['', '## 相同题干检查', '', '以下题号去除空白后题干相同，保留全部原题，未自动合并；选项和答案可能有差异。', '']
lines += ['- ' + '、'.join(map(str, ids)) for ids in duplicates] or ['未发现相同题干。']
lines += ['', '## 逐题分类与标签', '', '| 原题号 | 主分类 | 标签 | 题干 |', '| ---: | --- | --- | --- |']
for q in bank:
    stem = q['stem'].replace('\n', ' ').replace('|', '\\|')
    lines.append(f"| {q['id']} | {q['categories'][0]} | {'、'.join(q['tags'])} | {stem} |")
(Path(__file__).resolve().parent / '分类索引.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(f'{len(bank)} questions; {len(counts)} categories; same-stem groups: {duplicates}')
