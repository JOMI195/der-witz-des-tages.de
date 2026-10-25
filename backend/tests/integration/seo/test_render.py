import pytest

from seo.render import render_all
from seo.tasks import render_seo_pages
from tests.support import seed

pytestmark = pytest.mark.django_db

TEMPLATE = (
    "<!doctype html><html><head><title>SPA</title>"
    '<meta name="description" content="spa"></head>'
    '<body><div id="root"></div></body></html>'
)


@pytest.fixture
def seo_dir(settings, tmp_path):
    settings.SEO_DIR = tmp_path
    settings.SITE_ORIGIN = "https://example.test"
    return tmp_path


def test_nothing_is_rendered_without_the_template(seo_dir):
    assert render_all() == []


def test_renders_home_gallery_and_sitemap(seo_dir):
    (seo_dir / "template.html").write_text(TEMPLATE, encoding="utf-8")

    written = render_all()

    assert {path.split(str(seo_dir))[1] for path in written} == {
        "/index.html",
        "/galerie/index.html",
        "/galerie/page-1.html",
        "/sitemap.xml",
    }
    home = (seo_dir / "index.html").read_text(encoding="utf-8")
    assert seed.latest_joke_of_the_day()["text"] in home
    assert '<link rel="canonical" href="https://example.test/"' in home
    assert "<title>SPA</title>" not in home
    gallery = (seo_dir / "galerie" / "index.html").read_text(encoding="utf-8")
    for entry in seed.jokes_of_the_day_with_picture():
        assert entry["text"] in gallery
    sitemap = (seo_dir / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://example.test/galerie/</loc>" in sitemap


def test_task_reports_the_rendered_count(seo_dir):
    (seo_dir / "template.html").write_text(TEMPLATE, encoding="utf-8")

    assert render_seo_pages() == {"rendered": 4}
