import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent)); import footage as F
PAGE = '<title>Two girls having fun in a nightclub - Free Stock Video</title><a data-license="%s">x</a> https://assets.mixkit.co/videos/42292/42292-720.mp4'
class T(unittest.TestCase):
    def test_free_clip(s): r = F.mixkit(PAGE % 'videoFree', 'https://mixkit.co/free-stock-video/two-girls-having-fun-in-a-nightclub-42292/', 'https://mixkit.co/free-stock-video/two-girls-having-fun-in-a-nightclub-42292/'); s.assertTrue(r['ok']); s.assertIn('Two girls', r['title'])
    def test_restricted(s): r = F.mixkit(PAGE % 'videoRestricted', 'https://mixkit.co/free-stock-video/two-girls-42292/', 'https://mixkit.co/free-stock-video/two-girls-42292/'); s.assertFalse(r['ok']); s.assertIn('restricted', r['why'])
    def test_link_opens_another_clip(s): r = F.mixkit(PAGE % 'videoFree', 'https://mixkit.co/free-stock-video/woman-making-the-ok-sign-42292/', 'https://mixkit.co/free-stock-video/two-girls-having-fun-in-a-nightclub-42292/'); s.assertFalse(r['ok']); s.assertIn('another clip', r['why'])
    def test_commons_licences(s):
        for l, ok in (('Public domain', 1), ('CC0', 1), ('CC BY 4.0', 1), ('CC BY-SA 3.0', 1), ('CC BY-NC 4.0', 0), ('CC BY-ND 2.0', 0), ('Fair use', 0), ('', 0)): s.assertEqual(F.free(l), bool(ok), l)
    def test_unknown_site_is_refused(s): r = F.check('https://www.gettyimages.com/detail/news-photo/123'); s.assertFalse(r['ok'])
if __name__ == '__main__': unittest.main()
