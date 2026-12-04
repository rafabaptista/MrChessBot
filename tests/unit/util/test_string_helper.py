import unittest

import tests.support  # noqa: F401
from util.string_helper import (
    get_arena_duration_info,
    is_from_lichess_domain,
    remove_comma,
    remove_empty_spaces,
    remove_quote,
    remove_url_scheme,
)


class TestStringHelper(unittest.TestCase):
    def test_remove_quote(self):
        self.assertEqual(remove_quote('"hello"'), "hello")
        self.assertEqual(remove_quote('a"b"c'), "abc")
        self.assertEqual(remove_quote("no quotes"), "no quotes")

    def test_remove_url_scheme(self):
        self.assertEqual(
            remove_url_scheme("https://lichess.org/abcdefgh"),
            "lichess.org/abcdefgh",
        )
        self.assertEqual(
            remove_url_scheme("http://lichess.org/abcdefgh"),
            "lichess.org/abcdefgh",
        )
        self.assertEqual(
            remove_url_scheme("lichess.org/abcdefgh"),
            "lichess.org/abcdefgh",
        )

    def test_remove_empty_spaces(self):
        self.assertEqual(remove_empty_spaces("a b  c"), "abc")
        self.assertEqual(remove_empty_spaces("nospaces"), "nospaces")

    def test_remove_comma(self):
        self.assertEqual(remove_comma("a,b,c"), "abc")
        self.assertEqual(remove_comma("nocomma"), "nocomma")

    def test_is_from_lichess_domain_valid(self):
        self.assertTrue(is_from_lichess_domain("https://lichess.org/abc12345"))
        self.assertTrue(is_from_lichess_domain("lichess.org/abc12345"))
        self.assertTrue(is_from_lichess_domain('"https://lichess.org/abc12345"'))

    def test_is_from_lichess_domain_invalid(self):
        self.assertFalse(is_from_lichess_domain("https://chess.com/game/123"))
        self.assertFalse(is_from_lichess_domain("http://lichess.org/abc12345"))
        self.assertFalse(is_from_lichess_domain("random text"))
        self.assertFalse(is_from_lichess_domain(""))

    def test_get_arena_duration_info(self):
        self.assertEqual(get_arena_duration_info(1), "60m")
        self.assertEqual(get_arena_duration_info(1.5), "90m")
        self.assertEqual(get_arena_duration_info(0.5), "30m")
        self.assertEqual(get_arena_duration_info(2), "120m")


if __name__ == "__main__":
    unittest.main()
