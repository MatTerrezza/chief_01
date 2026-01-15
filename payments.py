from yookassa import Configuration, Payment
import uuid
import config

class YooKassaPayment:
    def __init__(self):
        """Инициализация ЮKassa"""
        Configuration.account_id = config.Config.YOOKASSA_SHOP_ID
        Configuration.secret_key = config.Config.YOOKASSA_SECRET_KEY
    
    def create_payment(self, user_id, amount, description, email=None):
        """
        Создание платежа для курса
        
        Args:
            user_id: ID пользователя
            amount: Сумма в рублях (3000)
            description: Описание платежа
            email: Email покупателя для чека
        """
        payment_id = str(uuid.uuid4())
        
        # Формируем данные для чека
        receipt_data = {
            "customer": {},
            "items": [
                {
                    "description": description,
                    "quantity": "1",
                    "amount": {
                        "value": str(amount),
                        "currency": "RUB"
                    },
                    "vat_code": 1,
                    "payment_mode": "full_prepayment",
                    "payment_subject": "service"
                }
            ]
        }
        
        if email:
            receipt_data["customer"]["email"] = email
        
        payment_data = {
            "amount": {
                "value": str(amount),
                "currency": "RUB"
            },
            "confirmation": {
                "type": "redirect",
                "return_url": f"https://t.me/{config.Config.BOT_TOKEN.split(':')[0]}"
            },
            "capture": True,
            "description": description,
            "receipt": receipt_data,
            "metadata": {
                "user_id": str(user_id),
                "product": "7 завтраков от Шефа",
                "bot_payment": True
            }
        }
        
        try:
            payment = Payment.create(payment_data, payment_id)
            return {
                'id': payment.id,
                'status': payment.status,
                'confirmation_url': payment.confirmation.confirmation_url,
                'amount': float(payment.amount.value),
                'metadata': payment.metadata
            }
        except Exception as e:
            print(f"Ошибка создания платежа: {e}")
            try:
                # Пробуем без чека
                del payment_data["receipt"]
                payment = Payment.create(payment_data, payment_id)
                return {
                    'id': payment.id,
                    'status': payment.status,
                    'confirmation_url': payment.confirmation.confirmation_url,
                    'amount': float(payment.amount.value),
                    'metadata': payment.metadata
                }
            except:
                raise e
    
    def check_payment(self, payment_id):
        """Проверка статуса платежа"""
        try:
            payment = Payment.find_one(payment_id)
            
            return {
                'id': payment.id,
                'status': payment.status,
                'paid': payment.paid,
                'amount': float(payment.amount.value),
                'metadata': payment.metadata if hasattr(payment, 'metadata') else {}
            }
        except Exception as e:
            print(f"❌ Ошибка запроса к ЮKassa: {e}")
            return {'error': str(e)}
