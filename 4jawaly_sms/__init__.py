"""Legacy source client. Install sms4jawaly_py for the packaged SDK."""
from .client import SMS4JawalyClient
from .exceptions import SMSGatewayException

SMSGateway = SMS4JawalyClient
__all__ = ["SMSGateway", "SMS4JawalyClient", "SMSGatewayException"]
