from unittest.mock import patch

import pytest

from sms4jawaly_py import SMS4JawalyClient, SMSGatewayError


@pytest.fixture
def request_mock():
    with patch("sms4jawaly_py.sms_gateway.requests.request") as request:
        request.return_value.status_code = 200
        yield request


def test_balance(request_mock):
    request_mock.return_value.json.return_value = {
        "code": 200, "message": "OK", "total_balance": 0, "packages": []
    }
    client = SMS4JawalyClient("id", "secret")
    assert client.get_balance().total_balance == 0
    args = request_mock.call_args[1]
    assert args["method"] == "GET"
    assert args["url"].endswith("/account/area/me/packages")
    assert args["params"]["is_active"] == 1
    assert args["timeout"] == 30


def test_senders(request_mock):
    request_mock.return_value.json.return_value = {
        "code": 200, "message": "OK",
        "items": [{"id": 1, "sender_name": "Shop", "status": 1}],
    }
    client = SMS4JawalyClient("id", "secret")
    assert client.get_sender_names().items[0].sender_name == "Shop"
    assert request_mock.call_args[1]["url"].endswith("/account/area/senders")


def test_http_failure(request_mock):
    request_mock.return_value.status_code = 401
    with pytest.raises(SMSGatewayError, match="401"):
        SMS4JawalyClient("id", "secret").get_balance()
    request_mock.assert_called_once()
