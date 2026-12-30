from unittest.mock import patch

import pytest

from sms4jawaly_py import SMS4JawalyClient, SMSGatewayError


@pytest.fixture
def gateway():
    with patch("sms4jawaly_py.sms_gateway.requests.request") as request:
        request.return_value.status_code = 200
        request.return_value.json.return_value = {
            "code": 200, "job_id": "job", "message": "OK",
            "messages": [{"inserted_numbers": 1}],
        }
        yield SMS4JawalyClient("id", "secret", "Shop"), request


def test_send_single(gateway):
    client, request = gateway
    result = client.send_single_sms("001", "أهلًا")
    assert result.success and result.job_id == "job"
    assert (result.total_success, result.total_failed) == (1, 0)
    args = request.call_args[1]
    assert args["method"] == "POST"
    assert args["headers"]["Authorization"] == "Basic aWQ6c2VjcmV0"
    assert args["json"] == {
        "messages": [{"sender": "Shop", "text": "أهلًا", "numbers": ["001"]}]
    }


def test_partial_rejection(gateway):
    client, request = gateway
    item = request.return_value.json.return_value["messages"][0]
    item["error_numbers"] = [{"number": "002", "error": "invalid"}]
    result = client.send_sms(["001", "002"], "test")
    assert not result.success and result.job_id == "job"
    assert (result.total_success, result.total_failed) == (1, 1)
    assert result.messages[0].error_numbers[0].number == "002"


@pytest.mark.parametrize("body", [
    {"code": 422}, {"messages": [{"err_text": "Rejected"}]},
    {"messages": [{"inserted_numbers": 1}]}, None,
])
def test_failed_request_is_not_retried(gateway, body):
    client, request = gateway
    request.return_value.json.return_value = body
    with pytest.raises(SMSGatewayError):
        client.send_single_sms("001", "test")
    request.assert_called_once()


def test_empty_numbers(gateway):
    client, request = gateway
    with pytest.raises(SMSGatewayError):
        client.send_sms([], "test")
    request.assert_not_called()
