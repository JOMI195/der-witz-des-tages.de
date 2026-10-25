from seo import render


def test_absolute_prefixes_the_site_origin(settings):
    settings.SITE_ORIGIN = "https://example.test/"

    assert render.absolute("/api/media/x.jpg") == "https://example.test/api/media/x.jpg"
    assert render.absolute("https://cdn.test/x.jpg") == "https://cdn.test/x.jpg"
    assert render.absolute(None) is None


def test_esc_escapes_html_and_quotes():
    assert render.esc('<a href="x">') == "&lt;a href=&quot;x&quot;&gt;"
    assert render.esc(None) == ""


def test_truncate_collapses_whitespace_and_cuts_on_a_word():
    assert render.truncate("  kurz   und\n gut ") == "kurz und gut"
    assert render.truncate("eins zwei drei vier", length=12) == "eins zwei…"


def test_build_page_swaps_head_tags_and_fills_the_root():
    template = (
        "<html><head><title>Alt</title>"
        '<meta name="description" content="alt">'
        '<meta property="og:title" content="alt">'
        '</head><body><div id="root"></div></body></html>'
    )

    page = render.build_page(template, "<title>Neu</title>", "<p>Witz</p>")

    assert "<title>Alt</title>" not in page
    assert 'content="alt"' not in page
    assert "<title>Neu</title></head>" in page
    assert '<div id="root"><p>Witz</p></div>' in page
