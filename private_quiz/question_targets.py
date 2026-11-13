"""Option-reviewed question targets; independent of the subject category."""
import re

TARGETS = {
    '问地点': '7 40 46 50 51 55 57 61 95 105 115 138 147 148 172 177 178 191 214 225 236 238 244 246 264 268 280 309 313 338 349 365 368 392 397 409 410 425 438 443 448 458 460 476',
    '问人物': '6 14 56 68 69 91 103 113 121 170 196 207 229 243 256 347 354 440',
    '问外交关系': '77 133 185 258 312 325 372 391 424',
    '问名称与型号': '3 10 12 19 20 21 22 27 28 32 35 37 39 41 43 63 70 79 86 92 97 108 116 117 120 122 124 126 129 140 154 173 174 175 179 192 198 199 203 206 209 212 213 218 224 226 231 232 234 235 239 241 242 250 251 252 255 257 260 261 266 270 271 273 281 291 302 303 305 308 310 311 318 320 324 331 332 333 346 355 360 375 380 386 390 394 395 396 403 407 408 415 418 421 428 431 434 435 436 437 442 451 453 457 462 463 471',
}


def targets(question, subject):
    result = [label for label, ids in TARGETS.items() if str(question['id']) in ids.split()]
    choices, stem = question['options'], question['stem']
    # Dates/years are inferred from the answer choices, not dates in the news lead.
    if all(re.fullmatch(r'(?:\d{4}年)?\d{1,2}月\d{1,2}日|\d{4}(?:年)?', choice) for choice in choices):
        result.append('问时间')
    elif not re.search(r'几项|几条|正确的有|正确的是几|错误的有', stem):
        if all(re.fullmatch(r'[\d.%;；、一二三四五六七八九十百]+(?:周年|年|届|亿吨|万亿元|倍|吨|项|特斯拉)?', choice) for choice in choices):
            result.append('问周年与届次' if subject in ('纪念日期、届次与周年', '建交与伙伴关系周年') else '问数量与比例')
    if subject == '大会、活动与宣传日主题':
        result.append('问主题与口号')
    return result
