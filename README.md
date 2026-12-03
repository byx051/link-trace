# link-trace

<p>
  <a href="https://pypi.org/project/link-trace-cli/"><img src="https://img.shields.io/pypi/v/link-trace-cli?style=flat-square&labelColor=000&color=222&label=pypi" alt="pypi"></a>
  <a href="https://pypi.org/project/link-trace-cli/"><img src="https://img.shields.io/pypi/pyversions/link-trace-cli?style=flat-square&labelColor=000&color=222" alt="python"></a>
  <a href="https://github.com/byx051/link-trace/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/byx051/link-trace/ci.yml?style=flat-square&labelColor=000&label=tests" alt="tests"></a>
  <img src="https://img.shields.io/badge/dependencies-0-222?style=flat-square&labelColor=000" alt="zero dependencies">
  <img src="https://img.shields.io/github/license/byx051/link-trace?style=flat-square&labelColor=000&color=222" alt="license">
</p>

see where a link really goes before you click it. link-trace follows every redirect hop by hop, without running any of the page's code, and flags the tricks phishing links use.

```bash
pip install link-trace-cli
```

```
$ link-trace bit.ly/3xample

link-trace > https://bit.ly/3xample

   1. 301  https://bit.ly/3xample
      via http 301
      ! link shortener
   2. 302  http://track.example.net/c?id=91
      via http 302
      ! no https
   3. 200  https://xn--pypal-4ve.com/login
      title Log in to your account
      ! punycode host, may be a lookalike: pаypal.com

  final  https://xn--pypal-4ve.com/login
  hops   3  (domain changed)
  verdict 3 red flag(s)
```

## what it catches

- http redirects (301, 302, 307, 308) plus meta refresh and simple javascript redirects
- link shorteners hiding the real destination
- punycode lookalike domains (a cyrillic `а` instead of a latin `a`)
- raw ip addresses instead of domains
- the `user@host` trick, where everything before `@` is ignored
- https to http downgrades, redirect loops, very deep subdomains

## options

```
link-trace URL [--json] [--max 15]
```

it only reads the first 64 kb of each page and never executes javascript, so it is safe to point at links you do not trust.
