"""Unit tests for zatca_http.post: no network, `requests.post` is replaced."""

import unittest
from unittest.mock import patch

import frappe
import requests

from zatca_erpgulf.zatca_erpgulf import zatca_http


class TestZatcaHttp(unittest.TestCase):
    def test_no_reply_is_a_validation_error_the_callers_handle(self):
        for error in (requests.exceptions.ConnectTimeout, requests.exceptions.ReadTimeout,
                      requests.exceptions.ConnectionError, requests.exceptions.SSLError):
            with self.subTest(error=error.__name__), patch.object(requests, "post", side_effect=error("host:443")):
                with self.assertRaises(zatca_http.ZatcaUnreachable) as caught:
                    zatca_http.post("https://zatca.invalid", json={})
                self.assertIsInstance(caught.exception, frappe.ValidationError)
                self.assertNotIn("host:443", str(caught.exception))

    def test_the_wait_is_bounded_and_the_reply_is_returned(self):
        with patch.object(requests, "post", return_value="reply") as sent:
            self.assertEqual(zatca_http.post("https://zatca.invalid", json={"a": 1}), "reply")
        self.assertEqual(sent.call_args.kwargs["timeout"], (10, 30))
        self.assertEqual(sent.call_args.kwargs["json"], {"a": 1})

    def test_another_error_is_not_hidden(self):
        with patch.object(requests, "post", side_effect=KeyError("x")), self.assertRaises(KeyError):
            zatca_http.post("https://zatca.invalid")


if __name__ == "__main__":
    unittest.main()
