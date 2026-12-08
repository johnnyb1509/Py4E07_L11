"""Smoke tests that every pull request must pass:  python -m unittest -v"""
import unittest

from backend.app import create_app


class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    def test_health(self):
        self.assertEqual(self.client.get("/health").get_json(), {"status": "ok"})

    def test_page_renders(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_filtered_api(self):
        url = "/api/dashboard?sku=COFFEE&warehouse=N&horizon=4&uplift=20"
        data = self.client.get(url).get_json()
        self.assertEqual(len(data["forecast"]), 4)
        self.assertEqual(len(data["inventory"]), 1)

    def test_bad_input_is_rejected(self):
        for query in ("sku=UNKNOWN", "horizon=abc", "uplift=999"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get("/api/dashboard?" + query).status_code, 400)

    def test_secret_is_never_returned(self):
        self.app.config["SECRET_KEY"] = "do-not-leak"
        response = self.client.get("/config")
        self.assertTrue(response.get_json()["secret_configured"])
        self.assertNotIn(b"do-not-leak", response.data)


if __name__ == "__main__":
    unittest.main()
