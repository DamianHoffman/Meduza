"""Testy funkcji-atrap, które może wywoływać Claude (services/tools.py)."""
import unittest

from services import tools


class ToolTests(unittest.TestCase):
    def test_order_lookup_is_case_insensitive(self):
        """sprawdzanie zamówienia działa niezależnie od wielkości liter"""
        result = tools.check_order_status("a1001")
        self.assertTrue(result["found"])
        self.assertEqual(result["status"], "Wysłane")

    def test_unknown_order_is_reported_not_invented(self):
        """nieznane zamówienie jest zgłaszane jako nieznalezione, a nie wymyślane"""
        self.assertFalse(tools.check_order_status("Z9999")["found"])
        self.assertFalse(tools.process_return_request("Z9999", "n/a")["accepted"])

    def test_booking_returns_a_confirmation_id(self):
        """umówienie terminu zwraca numer potwierdzenia"""
        result = tools.book_appointment("Test", "2026-09-02", "15:00", "konsultacja projektowa")
        self.assertTrue(result["confirmed"])
        self.assertTrue(result["confirmation_id"].startswith("APT-"))

    def test_return_request_returns_an_rma_number(self):
        """założenie zwrotu zwraca numer RMA"""
        result = tools.process_return_request("A1002", "zły kolor")
        self.assertTrue(result["accepted"])
        self.assertTrue(result["rma_number"].startswith("RMA-"))

    def test_every_tool_schema_has_a_matching_function(self):
        """każdy schemat funkcji widoczny dla Claude ma odpowiadającą mu funkcję w Pythonie"""
        names = {schema["name"] for schema in tools.TOOL_SCHEMAS}
        self.assertEqual(names, set(tools.TOOL_FUNCTIONS))


if __name__ == "__main__":
    unittest.main()
