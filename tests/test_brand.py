import hashlib
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = 'headhunter-kyusyokusha-v7.html'
PAGES = (HOME, 'terms.html', 'privacy.html')

class CareerBrand(unittest.TestCase):
    def test_public_brand_labels(self):
        for name in PAGES:
            with self.subTest(name=name):
                text = (ROOT / name).read_text()
                self.assertNotRegex(text, r'HEAD\s*HUNTER')
                self.assertIn('SCOUTIA', text)

    def test_line_card_media_stays(self):
        # SCOUTIA本部のLINEで送ったカードの動画と画像。LINEは開くたびにこのURLを読むので、消すと送信済みのカードが壊れる。
        # 置き場所が /t/<36文字>/ なのは、配信システムがURLを計測用リンクに置き換えるときに、この形だけ対象外になるため。
        folder = ROOT / 't' / 'd660d903-aa1c-429d-b648-2d7755a6dcc1'  # 2026-12-31 投稿クリエイティブのお知らせ
        self.assertEqual({f.name for f in folder.iterdir()}, {'announce.mp4', 'announce.jpg'})
        self.assertLess((folder / 'announce.jpg').stat().st_size, 1_000_000)  # LINEの上限（最初の画像は1MBまで）

    def test_only_current_pages_are_published(self):
        # 旧名「HEADHUNTER」の古いLP（v5・v6）は、URLを直接打つと開けていたため削除した（2026-12-30）。
        # 古いURLは今のLPへ転送する。元のファイルは git の履歴（f333d99）に残っている。
        self.assertEqual({p.name for p in ROOT.glob('*.html')}, set(PAGES))
        redirects = {r['source']: r['destination'] for r in json.loads((ROOT / 'vercel.json').read_text())['redirects']}
        self.assertEqual(redirects, {f'/headhunter-kyusyokusha-v{n}.html': '/' for n in (5, 6)})

    def test_home_does_not_sell_agent_screening(self):
        # 審査のしかたを簡単にする方向で見直しているため、「厳しい審査を通過した」とは書かない（2026-12-29）。
        # 「公認」は、国の公認と読まれないように「SCOUTIA公認」とつなげる（人物カードの小さな札だけは「公認エージェント」のまま）。
        text = (ROOT / HOME).read_text()
        self.assertNotIn('審査', text)
        without_badges = text.replace('<span class="hh-badge">公認エージェント</span>', '')
        self.assertNotRegex(without_badges, r'(?<!SCOUTIA)公認')

    def test_three_home_logos_use_official_local_assets(self):
        text = (ROOT / HOME).read_text()
        sources = re.findall(r'<img class="career-brand-logo" src="(/[^\"]+)" alt="SCOUTIA"', text)
        self.assertEqual(sources, ['/assets/scoutia-blue.svg', '/assets/scoutia-blue.svg', '/assets/scoutia-white.svg'])
        # Original SVG bytes from the approved SCOUTIA-logo-kit.zip.
        hashes = {
            '/assets/scoutia-blue.svg': '6e00d189b636dfebcccdd203b98950672fd8f835e32173dd59ab1c3b12cab9e7',
            '/assets/scoutia-white.svg': '600cd97cfe6a38a775f0941bb006108adc27d290e64f6e6e12ceea36b5123877',
        }
        for src, expected in hashes.items():
            self.assertEqual(hashlib.sha256((ROOT / src.lstrip('/')).read_bytes()).hexdigest(), expected)

    def test_legal_terms_and_hrefs_change_only_by_brand(self):
        for name in PAGES[1:]:
            original = subprocess.check_output(['git', 'show', '3dc50dc:' + name], cwd=ROOT, text=True)
            self.assertEqual((ROOT / name).read_text(), original.replace('HEAD HUNTER', 'SCOUTIA').replace('https://career.head-hunter.jp/', 'https://career.scoutia.jp/'))

    def test_home_navigation_and_behaviour_are_preserved(self):
        original = subprocess.check_output(['git', 'show', '3dc50dc:' + HOME], cwd=ROOT, text=True)
        now = (ROOT / HOME).read_text()
        self.assertEqual(re.findall(r'<script\b.*?</script>', original, re.S), re.findall(r'<script\b.*?</script>', now, re.S))
        self.assertEqual(re.findall(r'<a\b[^>]*href="([^"]+)"', original), re.findall(r'<a\b[^>]*href="([^"]+)"', now))
