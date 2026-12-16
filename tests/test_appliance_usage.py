"""Tests for get_appliance_usage handling of partial and failing responses."""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from custom_components.fpl import FplMainRegionApiClient as client_module
from custom_components.fpl.FplMainRegionApiClient import FplMainRegionApiClient


def make_response(payload):
    response = MagicMock()
    response.status = 200
    response.json = AsyncMock(return_value=payload)
    return response


class ApplianceUsageApiClientTests(unittest.IsolatedAsyncioTestCase):
    def make_client(self, response=None, error=None):
        client = FplMainRegionApiClient("user", "pass", None, MagicMock())
        if error is not None:
            client.session.post = AsyncMock(side_effect=error)
        else:
            client.session.post = AsyncMock(return_value=response)
        return client

    async def test_missing_bill_periods_returns_empty_without_error(self):
        client = self.make_client(make_response({"data": {}}))

        with patch.object(client_module, "_LOGGER") as logger:
            data = await client.get_appliance_usage("account", "premise")

        self.assertEqual(data, {})
        logger.error.assert_not_called()
        logger.debug.assert_any_call(
            "Appliance usage response has no billPeriods for account %s", "account"
        )

    async def test_missing_data_returns_empty_without_error(self):
        client = self.make_client(make_response({"data": None}))

        with patch.object(client_module, "_LOGGER") as logger:
            data = await client.get_appliance_usage("account", "premise")

        self.assertEqual(data, {})
        logger.error.assert_not_called()
        logger.debug.assert_any_call(
            "Appliance usage response has no billPeriods for account %s", "account"
        )

    async def test_latest_bill_period_is_selected(self):
        client = self.make_client(
            make_response(
                {
                    "data": {
                        "billPeriods": [
                            {"billPeriod": "2", "categories": []},
                            {"billPeriod": "1", "categories": []},
                        ]
                    }
                }
            )
        )

        data = await client.get_appliance_usage("account", "premise")

        self.assertEqual(data["appliance_usage"]["billPeriod"], "1")

    async def test_unexpected_error_logs_endpoint_context(self):
        client = self.make_client(error=RuntimeError("boom"))

        with patch.object(client_module, "_LOGGER") as logger:
            data = await client.get_appliance_usage("account", "premise")

        self.assertEqual(data, {})
        logger.error.assert_called_once()
        args = logger.error.call_args.args
        self.assertEqual(args[0], "Error getting appliance usage data: %r")
        self.assertIsInstance(args[1], RuntimeError)


if __name__ == "__main__":
    unittest.main()
