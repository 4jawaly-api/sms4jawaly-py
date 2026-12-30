# SMS4Jawaly Python SDK

مكتبة فورجوالي لإرسال الرسائل النصية والاستعلام عن الرصيد وأسماء المرسلين من تطبيقات Python.

## التثبيت من GitHub

```sh
git clone https://github.com/4jawaly-api/sms4jawaly-py.git
cd sms4jawaly-py
python -m pip install .
```

اسم الحزمة عند الاستيراد هو `sms4jawaly_py`. اضبط متغيرات البيئة التالية على الخادم. يعرض ملف [.env.example](.env.example) أسماء المتغيرات بقيم تجريبية.

| Variable | الاستخدام |
| --- | --- |
| `SMS4JAWALY_API_KEY` | مفتاح التطبيق |
| `SMS4JAWALY_API_SECRET` | سرّ التطبيق |
| `SMS4JAWALY_SENDER` | اسم المرسل المعتمد، ويمكن تمريره عند الإرسال |

## قراءة بيانات الحساب

```python
from sms4jawaly_py import SMS4JawalyClient

client = SMS4JawalyClient()
print(client.get_balance().total_balance)
for sender in client.get_sender_names().items:
    print(sender.sender_name)
```

## إرسال رسالة

استدعاء الدالة التالية يرسل رسالة فعلية وقد يخصم من رصيدك. مرّر الأرقام كسلاسل نصية بصيغة دولية. تحقّق من حالة الطلب قبل إعادة المحاولة عند انقطاع الاتصال.

```python
from sms4jawaly_py import SMS4JawalyClient


def send_message(numbers, text, sender):
    client = SMS4JawalyClient()
    result = client.send_sms(numbers=numbers, message=text, sender=sender)
    return result.job_id, result.total_success, result.total_failed
```

تشير `total_success` إلى عدد الأرقام المقبولة للمعالجة. لمراجعة الرفض الجزئي استخدم `result.messages[0].error_numbers`. احتفظ بمعرّف الطلب لمتابعة التسليم. للأمثلة التي تقسّم الأرقام على عدة طلبات متوازية، راجع [أمثلة الإرسال الجماعي](https://github.com/4jawaly-api/4jawaly.com_bulk_sms/tree/main/python).

## English

Install this checkout with `python -m pip install .`. Configure the environment variables above. Use `get_balance()` and `get_sender_names()` for read-only checks. Pass a list of strings to `send_sms()` or call `send_single_sms(number, message)` with a configured sender. Each call submits a paid request. Check the result object for partial rejection. A job ID indicates acceptance for processing.

## Français

Installez ce dépôt avec `python -m pip install .` puis configurez les variables ci-dessus. Consultez le solde et les expéditeurs avant tout envoi. La méthode `send_sms()` accepte une liste de numéros au format texte. Conservez `job_id` et vérifiez les refus partiels avant de réessayer.

## اردو

تنصیب کے لیے `python -m pip install .` چلائیں۔ پہلے ماحول کے متغیرات مقرر کریں، پھر بیلنس اور بھیجنے والے کا نام دیکھیں۔ پیغام بھیجنے پر رقم کٹ سکتی ہے۔ دوبارہ کوشش کرنے سے پہلے `job_id` اور مسترد شدہ نمبروں کا جائزہ لیں۔

## Offline tests

```sh
python -m pip install -e . pytest
python -m pytest -q
```

The tests mock HTTP calls and need no API keys. The installed package lives in [src/sms4jawaly_py](src/sms4jawaly_py/). The [legacy client](4jawaly_sms/) is retained as source only. The [original CI template](ci/tests.yml.disabled) is inactive because it included automatic publication to PyPI.
