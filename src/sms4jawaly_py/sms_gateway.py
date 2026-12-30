import base64
import logging
import os
from typing import List, Dict, Any, Optional

import requests
from dotenv import load_dotenv

from .models import (
    SMSRequest, SMSResponse, BalanceResponse,
    SenderNamesResponse, MessageRequest
)

# تحميل المتغيرات البيئية
load_dotenv()

logger = logging.getLogger(__name__)

class SMSGatewayError(Exception):
    """خطأ في بوابة الرسائل"""
    pass

class SMS4JawalyClient:
    """عميل بوابة الرسائل"""
    
    def __init__(
        self,
        api_key: str = None,
        api_secret: str = None,
        sender: str = None,
        base_url: str = "https://api-sms.4jawaly.com/api/v1/"
    ):
        """تهيئة عميل بوابة الرسائل
        
        Args:
            api_key: مفتاح API (اختياري إذا تم تعيينه في المتغيرات البيئية)
            api_secret: كلمة سر API (اختياري إذا تم تعيينه في المتغيرات البيئية)
            sender: اسم المرسل (اختياري إذا تم تعيينه في المتغيرات البيئية)
            base_url: عنوان API الأساسي
        """
        self.base_url = base_url.rstrip("/") + "/"
        
        # استخدام المتغيرات البيئية إذا لم يتم تمرير القيم
        self.api_key = api_key or os.getenv('SMS4JAWALY_API_KEY')
        self.api_secret = api_secret or os.getenv('SMS4JAWALY_API_SECRET')
        self.sender = sender or os.getenv('SMS4JAWALY_SENDER')
        
        if not all([self.api_key, self.api_secret]):
            raise SMSGatewayError(
                "يجب توفير بيانات الاعتماد إما كمعاملات أو كمتغيرات بيئية"
            )
        
        # إنشاء رأس المصادقة
        credentials = f"{self.api_key}:{self.api_secret}"
        auth_hash = base64.b64encode(credentials.encode()).decode()
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Basic {auth_hash}"
        }

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """إرسال طلب إلى API
        
        Args:
            method: طريقة الطلب (GET, POST, etc.)
            endpoint: نقطة النهاية
            data: بيانات الطلب
            params: معلمات الطلب
            
        Returns:
            Dict[str, Any]: استجابة API
            
        Raises:
            SMSGatewayError: عند فشل الطلب
        """
        url = self.base_url + endpoint.lstrip("/")
        
        logger.debug("4Jawaly request %s %s", method, endpoint)
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                json=data,
                params=params,
                timeout=30,
                allow_redirects=False,
            )
            
            if not 200 <= response.status_code < 300:
                raise SMSGatewayError(
                    f"API request failed with status: {response.status_code}"
                )
                
            payload = response.json()
            if not isinstance(payload, dict):
                raise SMSGatewayError("Expected a JSON object")
            if str(payload.get("code", 200)) != "200" or payload.get("success") is False:
                raise SMSGatewayError(payload.get("message") or "Request rejected")
            return payload
            
        except requests.exceptions.RequestException as e:
            raise SMSGatewayError(f"Failed to make request: {e}")
            
    def send_sms(self, numbers: List[str], message: str, sender: Optional[str] = None) -> SMSResponse:
        """إرسال رسالة SMS
        
        Args:
            numbers: قائمة بأرقام الهواتف
            message: نص الرسالة
            sender: اسم المرسل
            
        Returns:
            SMSResponse: نتيجة الإرسال
            
        Raises:
            SMSGatewayError: عند فشل الإرسال
        """
        if not isinstance(numbers, list) or not numbers or not all(
            isinstance(n, str) and n.strip() for n in numbers
        ):
            raise SMSGatewayError("Provide a non-empty list of phone number strings")
        if not isinstance(message, str) or not message.strip():
            raise SMSGatewayError("Message is required")
        sender = sender or self.sender
        if not sender:
            raise SMSGatewayError("يجب توفير اسم المرسل إما كمعامل أو كمتغير بيئي")
        try:
            request = SMSRequest(
                messages=[
                    MessageRequest(
                        text=message,
                        numbers=numbers,
                        sender=sender
                    )
                ]
            )
            
            response = self._make_request(
                method="POST",
                endpoint="account/area/sms/send",
                data=request.model_dump() if hasattr(request, "model_dump") else request.dict()
            )
            
            items = response.get("messages")
            if not isinstance(items, list) or not items or not isinstance(items[0], dict):
                raise SMSGatewayError("Incomplete SMS response")
            if items[0].get("err_text"):
                raise SMSGatewayError(str(items[0]["err_text"]))
            if not response.get("job_id"):
                raise SMSGatewayError("Missing job ID. Check account history before retrying.")
            response["job_id"] = str(response["job_id"])
            response["total_success"] = sum(int(item.get("inserted_numbers", 0)) for item in items if isinstance(item, dict))
            response["total_failed"] = max(0, len(numbers) - response["total_success"])
            response["success"] = response["total_failed"] == 0
            return SMSResponse(**response)
            
        except (TypeError, ValueError) as exc:
            raise SMSGatewayError("Invalid response format") from exc
            
    def send_single_sms(self, number: str, message: str) -> SMSResponse:
        """إرسال رسالة SMS لرقم واحد
        
        Args:
            number: رقم الهاتف
            message: نص الرسالة
            
        Returns:
            SMSResponse: نتيجة الإرسال
        """
        return self.send_sms([number], message)
        
    def get_balance(self) -> BalanceResponse:
        """جلب رصيد الحساب
        
        Returns:
            BalanceResponse: معلومات الرصيد
            
        Raises:
            SMSGatewayError: عند فشل جلب الرصيد
        """
        try:
            params = {
                "is_active": 1,
                "order_by": "id",
                "order_by_type": "desc",
                "page": 1,
                "page_size": 10,
                "return_collection": 1
            }
            
            response = self._make_request(
                method="GET",
                endpoint="account/area/me/packages",
                params=params
            )
            
            return BalanceResponse(**response)
            
        except (TypeError, ValueError) as exc:
            raise SMSGatewayError("Invalid response format") from exc
            
    def get_sender_names(self) -> SenderNamesResponse:
        """جلب أسماء المرسلين
        
        Returns:
            SenderNamesResponse: قائمة بأسماء المرسلين
            
        Raises:
            SMSGatewayError: عند فشل جلب الأسماء
        """
        try:
            params = {
                "page_size": 10,
                "page": 1,
                "status": 1,
                "sender_name": "",
                "is_ad": "",
                "return_collection": 1,
                "order_by": "id",
                "order_by_type": "desc"
            }
            
            response = self._make_request(
                method="GET",
                endpoint="account/area/senders",
                params=params
            )
            
            return SenderNamesResponse(**response)
            
        except (TypeError, ValueError) as exc:
            raise SMSGatewayError("Invalid response format") from exc
