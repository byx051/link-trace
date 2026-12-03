from link_trace import cli


def test_flags_lookalikes_and_tricks():
    assert "link shortener" in cli.host_flags("https://bit.ly/abc")
    assert "no https" in cli.host_flags("http://example.com")
    assert any("punycode" in f for f in cli.host_flags("https://xn--pypal-4ve.com/login"))
    assert any("raw ip" in f for f in cli.host_flags("https://192.0.2.10/x"))
    assert any("@" in f for f in cli.host_flags("https://paypal.com@evil.test/"))


def test_clean_link_has_no_flags():
    assert cli.host_flags("https://github.com/byx051") == []


def test_finds_meta_and_js_redirects():
    url, how = cli.body_redirect('<meta http-equiv="refresh" content="0; url=/next">', "https://a.test/start")
    assert url == "https://a.test/next" and how == "meta refresh"
    url, how = cli.body_redirect("<script>window.location.href = 'https://b.test/'</script>", "https://a.test/")
    assert url == "https://b.test/" and how == "javascript redirect"
