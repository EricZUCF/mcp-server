import unittest
from jina_web_reader import JinaWebReader


class TestJinaWebReader(unittest.TestCase):
    def setUp(self):
        # Use a short timeout so failing requests don't hang tests
        self.reader = JinaWebReader(timeout=5)

    def test_fetch_example_com(self):
        docs = self.reader.read(["https://example.com"])
        self.assertEqual(len(docs), 1)
        d = docs[0]
        self.assertEqual(d["uri"], "https://example.com")
        self.assertIsNone(d["error"])
        self.assertIsInstance(d["text"], str)
        self.assertIsInstance(d["status_code"], int)
        self.assertEqual(d["status_code"], 200)

    def test_fetch_invalid_hostname(self):
        # .invalid is reserved for testing and should not resolve
        bad_url = "http://nonexistent.invalid"
        docs = self.reader.read([bad_url])
        self.assertEqual(len(docs), 1)
        d = docs[0]
        self.assertEqual(d["uri"], bad_url)
        self.assertIsNotNone(d["error"])
        self.assertEqual(d["text"], "")
        self.assertIsNone(d["status_code"])

    def test_read_multiple(self):
        urls = ["https://example.com", "http://nonexistent.invalid"]
        docs = self.reader.read(urls)
        self.assertEqual(len(docs), 2)
        # One should succeed, one should have an error
        has_success = any(d.get("status_code") == 200 for d in docs)
        has_error = any(d.get("error") for d in docs)
        self.assertTrue(has_success)
        self.assertTrue(has_error)


if __name__ == "__main__":
    unittest.main()
