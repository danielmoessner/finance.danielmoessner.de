import json
from unittest.mock import Mock, patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse

from apps.stocks.models import Bank, Stock

from .test_forms import StandardSetUpTestCase


class ReadTradePdfTestCase(StandardSetUpTestCase):
    def setUp(self):
        super().setUp()
        self.bank = Bank.objects.create(name="Test Bank", depot=self.depot)
        self.stock = Stock.objects.create(
            name="Test Stock",
            isin="US1234567890",
            depot=self.depot,
        )
        self.url = reverse("stocks:read_trade_pdf")

    def _pdf(self):
        return SimpleUploadedFile(
            "trade.pdf",
            b"%PDF-1.4\n%%EOF",
            content_type="application/pdf",
        )

    def _provider_response(self, data):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"output_text": json.dumps(data)}
        return response

    @override_settings(OPENAI_API_KEY="test-key", OPENAI_MODEL="test-model")
    @patch("apps.stocks.trade_pdf.requests.post")
    def test_pdf_values_are_returned_and_resolved(self, post):
        post.return_value = self._provider_response(
            {
                "date": "2026-12-20",
                "buy_or_sell": "BUY",
                "money_amount": "1234.56",
                "stock_amount": "10.0000",
                "bank": self.bank.pk,
                "stock": self.stock.pk,
            }
        )

        response = self.client.post(self.url, {"pdf": self._pdf()})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "bank": self.bank.pk,
                "stock": self.stock.pk,
                "date": "2026-12-20T12:00",
                "buy_or_sell": "BUY",
                "money_amount": "1234.56",
                "stock_amount": "10.0000",
            },
        )

    @override_settings(OPENAI_API_KEY="test-key", OPENAI_MODEL="test-model")
    @patch("apps.stocks.trade_pdf.requests.post")
    def test_unknown_stock_returns_error(self, post):
        post.return_value = self._provider_response(
            {
                "date": None,
                "buy_or_sell": None,
                "money_amount": None,
                "stock_amount": None,
                "bank": None,
                "stock": 999999,
            }
        )

        response = self.client.post(self.url, {"pdf": self._pdf()})

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json(), {"error": "Stock from PDF was not found"})

    @override_settings(OPENAI_API_KEY="test-key", OPENAI_MODEL="test-model")
    @patch("apps.stocks.trade_pdf.requests.post")
    def test_provider_receives_depot_choices(self, post):
        post.return_value = self._provider_response(
            {
                "date": None,
                "buy_or_sell": None,
                "money_amount": None,
                "stock_amount": None,
                "bank": self.bank.pk,
                "stock": self.stock.pk,
            }
        )

        self.client.post(self.url, {"pdf": self._pdf()})

        request_payload = post.call_args.kwargs["json"]
        prompt = request_payload["input"][0]["content"][0]["text"]
        schema = request_payload["text"]["format"]["schema"]
        self.assertIn(f"id {self.bank.pk}: Test Bank", prompt)
        self.assertIn(
            f"id {self.stock.pk}: Test Stock (US1234567890)",
            prompt,
        )
        self.assertIn(
            self.bank.pk,
            schema["properties"]["bank"]["anyOf"][0]["enum"],
        )
        self.assertIn(
            self.stock.pk,
            schema["properties"]["stock"]["anyOf"][0]["enum"],
        )

    @patch("apps.stocks.trade_pdf.requests.post")
    def test_non_pdf_is_rejected(self, post):
        upload = SimpleUploadedFile(
            "trade.txt",
            b"not a pdf",
            content_type="text/plain",
        )

        response = self.client.post(self.url, {"pdf": upload})

        self.assertEqual(response.status_code, 400)
        post.assert_not_called()

    def test_add_trade_form_contains_pdf_reader(self):
        response = self.client.get(reverse("stocks:add_trade"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Read trade from PDF")
        self.assertContains(response, "data-read-trade-pdf")
        self.assertNotContains(response, "data-trade-pdf-status")

    @override_settings(OPENAI_API_KEY="")
    @patch("apps.stocks.trade_pdf.requests.post")
    def test_missing_provider_configuration_returns_error(self, post):
        response = self.client.post(self.url, {"pdf": self._pdf()})

        self.assertEqual(response.status_code, 503)
        post.assert_not_called()
