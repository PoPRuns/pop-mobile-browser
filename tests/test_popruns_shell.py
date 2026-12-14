"""Both pages use the navbar, footer and theme shared with the rest of PoPRuns."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = 'https://popruns.github.io/static/'


class SharedShellTests(unittest.TestCase):
    def test_pages_load_the_shared_navbar_footer_and_theme_in_order(self):
        for page, own_css in (('index.html', 'assets/home.css'), ('catalogue.html', 'assets/site.css')):
            with self.subTest(page=page):
                html = (ROOT / page).read_text(encoding='utf-8')
                for shared in ('theme.css', 'components.css', 'js/navbar.js', 'js/footer.js'):
                    self.assertIn(SHARED + shared, html)
                # The page's own styles, the shared tokens, this site's mapping of them, then the components.
                order = [html.index(own_css), html.index(SHARED + 'theme.css'),
                         html.index('assets/popruns-theme.css'), html.index(SHARED + 'components.css')]
                self.assertEqual(order, sorted(order))
                self.assertIn('<popruns-navbar tagline="Java Mobile Archive">', html)
                self.assertIn('<popruns-footer>', html)
                # The header and footer are the shared ones, not copies kept here.
                self.assertNotIn('<header', html)
                self.assertNotIn('<footer', html)

    def test_leaderboards_link_precedes_source_code_in_shared_navbar(self):
        for page in ('index.html', 'catalogue.html'):
            with self.subTest(page=page):
                html = (ROOT / page).read_text(encoding='utf-8')
                navbar = html.split('<popruns-navbar tagline="Java Mobile Archive">', 1)[1].split('</popruns-navbar>', 1)[0]
                link, = re.findall(r'<a\b[^>]*href="https://www\.speedrun\.com/pop_mobile"[^>]*>.*?</a>', navbar)
                for text in ('class="nav-link"', 'target="_blank"', 'rel="noopener noreferrer"',
                             'class="fa fa-trophy" aria-hidden="true"></i>', '<span class="nav-link-text">Leaderboards</span>'):
                    self.assertIn(text, link)
                self.assertLess(navbar.index(link), navbar.index('>Source code</span>'))

    def test_catalogue_heading_and_filters(self):
        html = (ROOT / 'catalogue.html').read_text(encoding='utf-8')
        heading = html.split('<div class="catalogue-heading">', 1)[1].split('</div>', 1)[0]
        self.assertIn('id="game-title"', heading)
        self.assertIn('id="family-selection-title" aria-live="polite" hidden', heading)
        self.assertNotIn('class="archive-link"', heading)
        toolbar = html.split('<div class="results-toolbar">', 1)[1].split('<div id="families"', 1)[0]
        self.assertLess(toolbar.index('id="family-back"'), toolbar.index('id="result-count"'))
        self.assertIn('>Text search</label>', html)
        self.assertNotIn('class="results-footer"', html)
        self.assertNotIn("$('result-dataset')", (ROOT / 'assets/app.js').read_text(encoding='utf-8'))
        for name in ('campaign', 'resolution', 'language', 'content'):
            self.assertIn(f'<select id="filter-{name}"><option value="">Any</option>', html)

    def test_credits_stay_visible_inside_the_shared_footer(self):
        for page in ('index.html', 'catalogue.html'):
            with self.subTest(page=page):
                html = (ROOT / page).read_text(encoding='utf-8')
                footer = html.split('<popruns-footer>', 1)[1].split('</popruns-footer>', 1)[0]
                self.assertIn('slot="extra"', footer)
                for text in ('Not affiliated with Ubisoft or Gameloft', 'Built with CheerpJ', 'freej2me-web',
                             'href="THIRD_PARTY_NOTICES.md"', 'issues/new?template=site-bug.md'):
                    self.assertIn(text, footer)

    def test_theme_maps_site_colours_onto_shared_tokens(self):
        css = (ROOT / 'assets/popruns-theme.css').read_text(encoding='utf-8')
        for mapping in ('--bg: var(--bg-dark)', '--ink: var(--text-main)', '--line: var(--gold-border)',
                        "--display: 'Trajan Pro Regular'"):
            self.assertIn(mapping, css)
        # The shared navbar is sticky at z-index 1000: dialogs and the toast must be drawn above it.
        self.assertRegex(css, r'\.modal-backdrop\s*\{[^}]*z-index:\s*1[1-9]\d\d')
        self.assertRegex(css, r'\.toast\s*\{\s*z-index:\s*1[1-9]\d\d')

    def test_404_page_is_shared_styled_and_published(self):
        html = (ROOT / '404.html').read_text(encoding='utf-8')
        for shared in ('theme.css', 'components.css', 'js/navbar.js', 'js/footer.js', 'images/404.png'):
            self.assertIn(SHARED + shared, html)
        self.assertIn('<popruns-navbar tagline="Java Mobile Archive">', html)
        # It is served for missing addresses at any depth, so it must not use relative addresses.
        self.assertIsNone(re.search(r'(?:href|src)="(?!https?://|/)', html))
        self.assertIn("'404.html'", (ROOT / 'tools/build_pages.py').read_text(encoding='utf-8'))

    def test_no_fonts_are_requested_from_google(self):
        for name in ('home.css', 'site.css', 'popruns-theme.css'):
            self.assertNotIn('fonts.googleapis.com', (ROOT / 'assets' / name).read_text(encoding='utf-8'))
        for page in ('index.html', 'catalogue.html'):
            self.assertIsNone(re.search(r'fonts\.(googleapis|gstatic)\.com', (ROOT / page).read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
