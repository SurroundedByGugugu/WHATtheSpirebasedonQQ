"""Reviewed assignments for the 2026-11-19 bank; rerun only after review."""
import hashlib
import json
from pathlib import Path
from build import parse_questions
from question_targets import targets

HERE = Path(__file__).resolve().parent
GROUPS = {
    '大会、活动与宣传日主题': '',
    '会议活动举办地': '55 61 95 147 177 214 225 244 246 264 268 349 368 443 448 456',
    '建交与伙伴关系周年': '151 299 316 370 372 444',
    '外交关系与国际合作': '77 103 133 158 165 185 190 191 192 205 210 240 258 297 301 307 308 312 322 325 326 338 345 347 371 380 386 391 399 408 424',
    '航天发射：火箭、卫星与地点': '7 12 79 105 115 120 129 154 171 172 203 212 224 239 242 252 255 260 280 303 305 309 313 346 360',
    '航天工程与深空探测': '57 84 89 163 209 320 374 404 451 457 464 471',
    '法规与标准施行时间': '45 59 74 80 87 119 143 164 193 364 383 401 405 427 447',
    '政策规划与制度文件': '1 10 27 48 54 75 96 102 110 116 125 155 204 208 213 227 228 233 237 289 294 302 323 328 376 432 441 442 446 450 459 468',
    '重要讲话与党政工作': '4 9 13 16 23 26 38 63 78 82 134 141 150 168 200 215 281 327 329 337 340 359 426',
    '专题学习与协商议题': '109 132 298 362 363',
    '重要文章与著作': '21 43 126 169 271 273',
    '经济、产业与贸易数据': '8 17 18 24 30 33 36 46 49 67 72 93 98 128 136 144 148 153 178 184 186 230 248 262 275 284 285 315 321 342 343 352 358 365 367 369 378 384 392 393 402 411 414 420 438 465 467 472',
    '能源电力与油气工程': '19 20 28 35 37 52 58 65 73 97 140 174 197 199 206 232 238 291 330 331 356 373 385 412 435 436 439 453 458 460 476',
    '舰船邮轮与海洋装备': '41 51 117 122 156 231 234 235 257 270 310 333 355 375 396 403 407 415 434 462',
    '交通水利与基础设施': '2 3 22 70 218 261 332 418 428 437',
    '航空器与发动机': '32 39 83 198 311 353',
    '科技成果与人工智能': '40 42 86 92 108 112 121 124 130 162 173 175 179 183 188 216 221 241 266 293 348 394 395 429 449 463 474',
    '生态环境与自然资源': '47 137 149 180 182 236 387 397 409 410 425 461',
    '农业粮食与乡村发展': '118 211 277',
    '教育文化与社会民生': '50 138 142',
    '人物荣誉与奖项': '6 14 56 68 69 91 196 207 318 390 440',
    '体育赛事与成绩': '113 127 160 170 226 229 243 250 251 256 354 398 421',
    '纪念日期、届次与周年': '60 100 131 157 167 202 219 269 292 324 423',
    '国防军事与装备': '11 431',
}


def main():
    bank = parse_questions((HERE / 'questions.txt').read_text(encoding='utf-8-sig'))
    assignments = {}
    for category, numbers in GROUPS.items():
        for number in map(int, numbers.split()):
            if number in assignments:
                raise ValueError(f'Duplicate assignment: {number}')
            assignments[number] = category
    missing = []
    overrides, fingerprints = {}, {}
    for q in bank:
        category = assignments.get(q['id'])
        if category is None:
            if '主题' in q['stem'] or q['id'] == 473:
                category = '大会、活动与宣传日主题'
            else:
                missing.append(q)
                continue
        if q['id'] == 372:
            category = '外交关系与国际合作'
        overrides[str(q['id'])] = list(dict.fromkeys([*targets(q, category), category]))
        fingerprints[str(q['id'])] = hashlib.sha256(q['stem'].encode()).hexdigest()
    if missing:
        for q in missing:
            print(q['id'], q['stem'])
        raise SystemExit(f'{len(missing)} questions need review')
    target_order = ['问地点', '问外交关系', '问时间', '问周年与届次', '问数量与比例', '问人物', '问名称与型号', '问主题与口号']
    config = {'reviewed_on': '2026-11-19', 'category_order': target_order + list(GROUPS),
              'rules': [], 'overrides': overrides, 'stem_sha256': fingerprints}
    (HERE / 'categories.json').write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Classified {len(bank)} questions into {len(set(c for values in overrides.values() for c in values))} categories')


if __name__ == '__main__':
    main()
