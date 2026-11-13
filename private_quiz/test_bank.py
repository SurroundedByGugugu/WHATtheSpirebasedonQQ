import importlib.util
from pathlib import Path
import re
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('quiz_build', HERE / 'build.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
SAMPLE = '1. 第一行\n第二行\n①子项\nA. 甲\nB. 乙\nC. 丙\nD. 丁\n正确答案：C\n'


class BankTests(unittest.TestCase):
    def test_multiline_and_bom(self):
        q = builder.parse_questions('\ufeff' + SAMPLE)[0]
        self.assertIn('①子项', q['stem'])
        self.assertEqual(q['options'][q['answer']], '丙')

    def test_reject_incomplete_or_ambiguous_question(self):
        for bad in [SAMPLE.replace('正确答案：C', ''), SAMPLE.replace('B. 乙\n', ''),
                    SAMPLE.replace('正确答案：C', '正确答案：AC'), SAMPLE + SAMPLE]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                builder.parse_questions(bad)

    def test_real_bank_and_asset_references(self):
        bank = builder.load_bank()
        self.assertTrue(bank)
        self.assertTrue(all(q['categories'] and len(q['options']) == 4 for q in bank))
        assets = builder.build_assets()
        html = assets['private-quiz/index.html']
        for ref in re.findall(r'(?:src|href)="\./([^\"]+)"', html):
            self.assertIn('private-quiz/' + ref, assets)
        self.assertFalse(any(name.endswith('.txt') for name in assets))

    def test_reviewed_categories_follow_question_target(self):
        bank = {q['id']: q for q in builder.load_bank()}
        self.assertIn('问地点', bank[61]['categories'])
        self.assertEqual(bank[197]['categories'], ['能源电力与油气工程'])
        self.assertIn('建交与伙伴关系周年', bank[299]['categories'])
        self.assertIn('问地点', bank[105]['categories'])
        self.assertIn('问地点', bank[338]['categories'])
        self.assertIn('外交关系与国际合作', bank[338]['categories'])
        self.assertEqual(bank[372]['categories'], ['问外交关系', '外交关系与国际合作'])
        self.assertIn('选非题', bank[1]['tags'])
        self.assertIn('判断计数题', bank[38]['tags'])
        self.assertTrue(all(q['tags'] and q['categories'] and q['storageKey'] for q in bank.values()))


if __name__ == '__main__':
    unittest.main()
