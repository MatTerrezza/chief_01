from telebot import types
import config

class Buttons:
    @staticmethod
    def privacy_consent():
        """Клавиатура для согласия с политикой конфиденциальности"""
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("✅ Согласен", callback_data="privacy_agree"),
            types.InlineKeyboardButton("❌ Не согласен", callback_data="privacy_disagree"),
            types.InlineKeyboardButton("📄 Полный текст", callback_data="privacy_pdf")
        )
        return markup
    
    @staticmethod
    def main_menu():
        """Главное меню"""
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        markup.add(
            types.KeyboardButton("💳 Приобрести курс"),
            types.KeyboardButton("📚 О курсе"),
            types.KeyboardButton("👨‍🍳 О Шефе")
        )
        return markup
    
    @staticmethod
    def buy_course_button():
        """Кнопка покупки курса"""
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("💳 Купить курс", callback_data='buy_course')
        )
        return markup
    
    @staticmethod
    def confirm_purchase():
        """Подтверждение покупки"""
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("✅ Да, хочу курс!", callback_data='confirm_buy'),
            types.InlineKeyboardButton("❌ Передумал", callback_data='cancel_buy')
        )
        return markup
    
    @staticmethod
    def payment_methods(payment_url, payment_id):
        """Методы оплаты"""
        markup = types.InlineKeyboardMarkup(row_width=2)
        
        markup.add(
            types.InlineKeyboardButton("💳 Оплатить", url=payment_url)
        )
        
        markup.row(
            types.InlineKeyboardButton("✅ Я оплатил", callback_data=f'check_{payment_id}'),
            types.InlineKeyboardButton("❌ Отмена", callback_data=f'cancel_pay_{payment_id}')
        )
        return markup
    
    @staticmethod
    def admin_menu():
        """Меню админа"""
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("📊 Статистика", callback_data='admin_stats'),
            types.InlineKeyboardButton("👥 Покупатели", callback_data='admin_buyers'),
            types.InlineKeyboardButton("💰 Платежи", callback_data='admin_payments')
        )
        return markup
    
    @staticmethod
    def back_to_menu():
        """Назад в меню"""
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(types.KeyboardButton("🏠 Главное меню"))
        return markup
    
    @staticmethod
    def social_links():
        """Социальные сети шефа"""
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("VK", url="https://vk.com/chefflebedev"),
            types.InlineKeyboardButton("Instagram", url="https://www.instagram.com/cheflebedev"),
            types.InlineKeyboardButton("YouTube", url="https://youtube.com/@cheflebedev"),
            types.InlineKeyboardButton("Telegram", url="https://t.me/fantomaskitchen")
        )
        return markup
