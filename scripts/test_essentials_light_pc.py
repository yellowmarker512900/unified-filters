"""Offline regression tests for the Essentials Light PC generator."""
import unittest
from build_essentials_light_pc import build, parse, include_url, valid_url, OMIT

ROOT = "https://raw.githubusercontent.com/yokoffing/filterlists/main/"
A = ROOT + "a.txt"
B = ROOT + "b.txt"
BASE = ROOT + "base.txt"
CHILD = ROOT + "child.txt"

def make(source_a, source_b="||second.example^", baseline="||baseline.example^", extra=None):
    data = {A: source_a, B: source_b, BASE: baseline}
    data.update(extra or {})
    return build(data.__getitem__, {"a": A, "b": B}, {"baseline": BASE})

def rules(output):
    return [(line, frozenset(scope)) for kind, line, scope in parse(A, lambda _: output) if kind == "rule"]

class BuildTests(unittest.TestCase):
    def test_exact_baseline_duplicate_only(self):
        out, report = make("||baseline.example^\n@@||baseline.example^\n||unique.example^")
        r = [x[0] for x in rules(out)]
        self.assertNotIn("||baseline.example^", r)
        self.assertIn("@@||baseline.example^", r)
        self.assertIn("||unique.example^", r)
        self.assertEqual(report["baseline_duplicates"], 1)

    def test_conditional_baseline_cannot_cover_unconditional_rule(self):
        out, _ = make("||unique.example^", baseline="!#if env_chromium\n||unique.example^\n!#endif")
        self.assertIn(("||unique.example^", frozenset()), rules(out))

    def test_unconditional_baseline_covers_conditional(self):
        out, report = make("!#if env_firefox\n||baseline.example^\n!#endif")
        self.assertEqual(report["baseline_duplicates"], 1)
        self.assertFalse(any(x[0] == "||baseline.example^" for x in rules(out)))

    def test_later_unconditional_deduplicates_earlier_conditional(self):
        out, report = make("!#if env_firefox\n||same.example^\n!#endif", "||same.example^")
        self.assertEqual(rules(out), [("||same.example^", frozenset())])
        self.assertEqual(report["local_duplicates"], 1)

    def test_else_is_not_if(self):
        out, _ = make("!#if env_firefox\n||same.example^\n!#else\n||same.example^\n!#endif")
        rr = [x[1] for x in rules(out) if x[0] == "||same.example^"]
        self.assertEqual(rr, [frozenset({("env_firefox", True)}), frozenset({("env_firefox", False)})])

    def test_nested_include_keeps_condition_and_order(self):
        out, report = make("!#if env_firefox\n!#include child.txt\n!#endif\n||last.example^",
                           extra={CHILD: "[Adblock Plus 2.0]\n! Licence: example\n!#if ext_ublock\n||embedded.example^$redirect=click2load.html\n!#endif"})
        r = rules(out)
        self.assertEqual(r[0], ("||embedded.example^$redirect=click2load.html",
                                frozenset({("env_firefox", True), ("ext_ublock", True)})))
        self.assertEqual(r[1][0], "||last.example^")
        self.assertNotIn("!#include ", out)
        self.assertEqual(out.count("[Adblock Plus 2.0]"), 1)
        self.assertIn("! Licence: example", out)
        self.assertEqual(report["kept"], len(r))

    def test_optional_paywall_include_not_introduced(self):
        target = next(iter(OMIT))
        out, _ = make("!#include " + target.rsplit("/", 1)[1] + "\n||keep.example^")
        self.assertIn("intentionally not imported", out)
        self.assertIn(("||keep.example^", frozenset()), rules(out))

    def test_empty_or_malformed_sources_fail(self):
        for bad in ["! comment only", "!#endif\n||a.example^",
                    "!#if env_firefox\n||a.example^", "!#unknown option\n||a.example^",
                    "!#if env_firefox\n!#else\n!#else\n!#endif\n||a.example^"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                make(bad)
        with self.assertRaises(ValueError):
            make("||a.example^", baseline="! empty")
        with self.assertRaises(KeyError):
            make("!#include missing.txt\n||a.example^")

    def test_include_cycle_and_unsafe_urls_rejected(self):
        with self.assertRaises(ValueError):
            make("!#include a.txt\n||a.example^")
        for bad in ["../other.txt", "%2e%2e/other.txt", "/absolute.txt",
                    "https://evil.example/x.txt", "//evil.example/x.txt",
                    "child.txt?x=1", "child.txt#x", r"..\other.txt"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                include_url(A, bad)
        for bad in ["http://raw.githubusercontent.com/a/b", "https://evil.example/x",
                    "https://user:pass@raw.githubusercontent.com/a/b"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                valid_url(bad)

    def test_deterministic_output_and_separate_exceptions(self):
        a = "||a.example^\n||a.example^$badfilter\n@@||a.example^\n||a.example^"
        out1, r1 = make(a)
        out2, r2 = make(a)
        self.assertEqual(out1, out2)
        self.assertEqual(r1, r2)
        self.assertEqual([x[0] for x in rules(out1)][:3],
                         ["||a.example^", "||a.example^$badfilter", "@@||a.example^"])
        self.assertEqual(r1["input"], r1["kept"] + r1["baseline_duplicates"] + r1["local_duplicates"])

if __name__ == "__main__":
    unittest.main()
