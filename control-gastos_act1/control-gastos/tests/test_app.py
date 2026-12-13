import os
import re
import tempfile
import unittest

from app import create_app
from app.utils import format_money, parse_amount


class AmountTests(unittest.TestCase):
    def test_valid_amounts(self):
        cases = {
            "25000": 2500000,
            "25.000": 2500000,
            "1.250.000,50": 125000050,
            "12,5": 1250,
            "12.50": 1250,
            "$ 3.000": 300000,
        }
        for text, cents in cases.items():
            self.assertEqual(parse_amount(text), cents, text)

    def test_invalid_amounts(self):
        for text in ["", "0", "-5", "abc", "1,000", "1.2.3", "nan", "1e9"]:
            with self.assertRaises(ValueError, msg=text):
                parse_amount(text)

    def test_format(self):
        self.assertEqual(format_money(2500000), "$ 25.000")
        self.assertEqual(format_money(2500050), "$ 25.000,50")


class AppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        app = create_app(
            {"TESTING": True, "DATABASE": os.path.join(self.tmp.name, "test.db")}
        )
        self.client = app.test_client()
        html = self.client.get("/categorias/").get_data(as_text=True)
        self.token = re.search(r'name="csrf_token" value="(\w+)"', html).group(1)

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, url, **data):
        data["csrf_token"] = self.token
        return self.client.post(url, data=data, follow_redirects=True)

    def page(self, url="/"):
        return self.client.get(url).get_data(as_text=True)

    def test_full_flow(self):
        self.post("/categorias/", name="Comida")
        self.post("/categorias/", name="Transporte")
        self.assertIn("ya existe", self.post("/categorias/", name="comida").get_data(as_text=True))

        self.post("/gastos", amount="25.000", category_id="1", note="Almuerzo")
        self.post("/gastos", amount="3000", category_id="2", note="Bus")

        self.assertIn("$ 28.000", self.page())

        filtered = self.page("/?category_id=1")
        self.assertIn("Almuerzo", filtered)
        self.assertNotIn("Bus", filtered)

        self.post("/gastos/1/borrar")
        html = self.page()
        self.assertNotIn("Almuerzo", html)
        self.assertIn("$ 3.000", html)

    def test_rejects_bad_input(self):
        self.post("/categorias/", name="Comida")
        for data in [
            {"amount": "x", "category_id": "1"},
            {"amount": "10", "category_id": "99"},
            {"amount": "10", "category_id": "1", "spent_on": "2026-13-01"},
        ]:
            self.assertEqual(self.post("/gastos", **data).status_code, 400, data)
        self.assertIn("No hay gastos", self.page())

    def test_post_without_token_is_rejected(self):
        response = self.client.post("/categorias/", data={"name": "X"})
        self.assertEqual(response.status_code, 400)

    def test_delete_missing_expense(self):
        self.assertEqual(self.post("/gastos/999/borrar").status_code, 404)


if __name__ == "__main__":
    unittest.main()
