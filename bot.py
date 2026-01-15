import telebot
from telebot import types
import threading
import schedule
import time
from datetime import datetime
import config
import database
import buttons
import payments
import os

class CourseBot:
    def __init__(self):
        self.bot = telebot.TeleBot(config.Config.BOT_TOKEN)
        self.db = database.Database()
        self.yookassa = payments.YooKassaPayment()
        self.pending_payments = {}  
        
        self.register_handlers()
        
        # Запуск планировщика для проверки платежей
        self.scheduler_thread = threading.Thread(target=self.run_scheduler, daemon=True)
        self.scheduler_thread.start()
    
    def run_scheduler(self):
        """Запуск фоновых задач"""
        schedule.every(5).minutes.do(self.auto_check_payments)
        
        while True:
            schedule.run_pending()
            time.sleep(60)
    
    def auto_check_payments(self):
        """Автоматическая проверка платежей"""
        try:
            pending_payments = self.db.get_pending_payments()
            
            for payment in pending_payments:
                payment_id = payment[0]
                user_id = payment[1]
                stored_status = payment[4]
                
                if stored_status == 'succeeded':
                    continue
                    
                if not self.check_privacy_consent(user_id):
                    continue
                
                payment_info = self.yookassa.check_payment(payment_id)
                
                if 'error' in payment_info:
                    continue
                
                current_status = payment_info.get('status')
                
                if current_status == 'succeeded':
                    if stored_status != 'succeeded':
                        self.db.update_payment_status(payment_id, 'succeeded')
                        
                        # Даем ПОЖИЗНЕННЫЙ доступ к курсу
                        self.db.add_course_purchase(user_id)
                        
                        # Уведомляем пользователя
                        try:
                            self.bot.send_message(
                                user_id,
                                f"✅ <b>Оплата подтверждена!</b>\n\n"
                                f"🎉 <b>Поздравляем с покупкой курса «7 завтраков от Шефа»!</b>\n\n"
                                f"🔗 <b>Ссылка на курс:</b>\n{config.Config.COURSE_LINK}\n\n"
                                f"📅 <b>Доступ:</b> ПОЖИЗНЕННЫЙ\n\n"
                                f"<i>Приятного обучения! 🍳</i>",
                                parse_mode='HTML',
                                disable_web_page_preview=True
                            )
                        except Exception as e:
                            print(f"Ошибка уведомления: {e}")
                            
        except Exception as e:
            print(f"Ошибка автопроверки: {e}")
    
    def ask_privacy_consent(self, chat_id):
        """Запрашивает согласие на обработку данных"""
        self.bot.send_message(
            chat_id,
            """🔒 <b>Согласие на обработку персональных данных</b>

Для использования бота необходимо ваше согласие на обработку персональных данных.

<b>Полный текст политики:</b>
/privacy_pdf - получить PDF файл

Нажимая «Согласен», вы подтверждаете ознакомление и принятие условий.""",
            parse_mode='HTML',
            reply_markup=buttons.Buttons.privacy_consent()
        )
    
    def check_privacy_consent(self, user_id):
        status = self.db.get_privacy_status(user_id)
        return status is True
    
    def process_successful_payment(self, user_id, payment_id):
        """Обработка успешного платежа за курс"""
        try:
            self.db.update_payment_status(payment_id, 'succeeded')
            self.db.add_course_purchase(user_id)
            
            success_message = (
                f"✅ <b>Оплата прошла успешно!</b>\n\n"
                f"🎉 <b>Поздравляем с покупкой курса «7 завтраков от Шефа»!</b>\n\n"
                f"🔗 <b>Ссылка на курс:</b>\n{config.Config.COURSE_LINK}\n\n"
                f"📅 <b>Доступ:</b> ПОЖИЗНЕННЫЙ\n\n"
                f"<i>Приятного обучения! 🍳</i>"
            )
            
            self.bot.send_message(
                user_id,
                success_message,
                parse_mode='HTML',
                disable_web_page_preview=True
            )
            
            return success_message
                
        except Exception as e:
            print(f"Ошибка обработки платежа: {e}")
            return f"❌ Ошибка обработки платежа: {e}"
    
    def register_handlers(self):
        @self.bot.message_handler(commands=['start'])
        def start_handler(message):
            self.handle_start(message)
        
        @self.bot.message_handler(commands=['buy'])
        def buy_handler(message):
            self.handle_buy(message)
        
        @self.bot.message_handler(commands=['my_course'])
        def my_course_handler(message):
            self.handle_my_course(message)
        
        @self.bot.message_handler(func=lambda msg: msg.text == "💳 Приобрести курс")
        def buy_course_handler(message):
            self.handle_buy(message)
        
        @self.bot.message_handler(func=lambda msg: msg.text == "📚 О курсе")
        def about_course_handler(message):
            self.handle_about_course(message)
        
        @self.bot.message_handler(func=lambda msg: msg.text == "👨‍🍳 О Шефе")
        def about_chef_handler(message):
            self.handle_about_chef(message)
        
        @self.bot.callback_query_handler(func=lambda call: call.data in ["privacy_agree", "privacy_disagree", "privacy_pdf"])
        def privacy_callback_handler(call):
            self.handle_privacy_callback(call)
        
        @self.bot.callback_query_handler(func=lambda call: call.data in ['buy_course', 'confirm_buy', 'cancel_buy'])
        def purchase_callback_handler(call):
            self.handle_purchase_callback(call)
        
        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('check_'))
        def check_payment_handler(call):
            self.handle_check_payment(call)
        
        @self.bot.message_handler(content_types=['text'])
        def text_message_handler(message):
            self.handle_text_messages(message)
    
    def handle_start(self, message):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: /start в {message.chat.type} (ID: {message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        user_id = message.from_user.id
        self.db.add_user(
            user_id,
            message.from_user.username,
            message.from_user.first_name,
            message.from_user.last_name
        )
        
        privacy_status = self.check_privacy_consent(user_id)
        
        if privacy_status is None or privacy_status is False:
            try:
                self.bot.send_photo(
                    message.chat.id,
                    open(config.Config.WELCOME_PHOTO_PATH, 'rb'),
                    caption=(
                        "👋 <b>Добро пожаловать на мою кухню! Меня зовут Шеф Лебедев.</b>\n\n"
                        "Я создал уникальный видео-курс «7 завтраков от Шефа»!\n\n"
                        "🍳 <b>Что вас ждет:</b>\n"
                        "• 7 профессиональных видеоуроков\n"
                        "• Рецепты на любой вкус и настроение\n"
                        "• Подробные инструкции для новичков\n"
                        "• Секреты идеальных завтраков\n\n"
                        "💰 Всего за 3000 рублей вы получаете доступ к курсу НАВСЕГДА!"
                    ),
                    parse_mode='HTML'
                )
            except Exception as e:
                print(f"Ошибка отправки фото: {e}")
                self.bot.send_message(
                    message.chat.id,
                    "👋 <b>Добро пожаловать на мою кухню! Меня зовут Шеф Лебедев.</b>\n\n"
                    "Я создал уникальный видео-курс «7 завтраков от Шефа»!",
                    parse_mode='HTML'
                )
            
            if privacy_status is None:
                self.ask_privacy_consent(message.chat.id)
            else:
                self.bot.send_message(
                    message.chat.id,
                    "❌ Вы отказались от обработки персональных данных.\n"
                    "Для покупки курса необходимо согласие.",
                    reply_markup=buttons.Buttons.privacy_consent()
                )
            return
        
        # Если согласие уже есть
        try:
            self.bot.send_photo(
                message.chat.id,
                open(config.Config.WELCOME_PHOTO_PATH, 'rb'),
                caption=(
                    "👋 <b>С возвращением!</b>\n\n"
                    "Готовы освоить 7 потрясающих завтраков?\n\n"
                    "👇 Используйте кнопки меню для навигации"
                ),
                parse_mode='HTML'
            )
        except Exception as e:
            print(f"Ошибка отправки фото: {e}")
        
        self.bot.send_message(
            message.chat.id,
            "👇 <b>Выберите действие:</b>",
            reply_markup=buttons.Buttons.main_menu(),
            parse_mode='HTML'
        )
    
    def handle_privacy_callback(self, call):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if call.message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: callback в {call.message.chat.type} (ID: {call.message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        user_id = call.from_user.id
        self.db.add_user(
            user_id,
            call.from_user.username,
            call.from_user.first_name,
            call.from_user.last_name
        )
        
        if call.data == "privacy_agree":
            self.db.update_privacy_consent(user_id, True)
            
            self.bot.edit_message_text(
                "✅ <b>Согласие принято!</b>\n\nБлагодарим за доверие!",
                call.message.chat.id,
                call.message.message_id,
                parse_mode='HTML'
            )
            
            self.bot.send_message(
                call.message.chat.id,
                "👇 <b>Выберите действие:</b>",
                reply_markup=buttons.Buttons.main_menu(),
                parse_mode='HTML'
            )
            
        elif call.data == "privacy_disagree":
            self.db.update_privacy_consent(user_id, False)
            
            self.bot.edit_message_text(
                "❌ <b>Вы отказались от обработки персональных данных</b>\n\nДля покупки курса необходимо согласие.",
                call.message.chat.id,
                call.message.message_id,
                parse_mode='HTML'
            )
        
        elif call.data == "privacy_pdf":
            if os.path.exists(config.Config.PRIVACY_PDF_PATH):
                with open(config.Config.PRIVACY_PDF_PATH, 'rb') as pdf_file:
                    self.bot.send_document(
                        call.message.chat.id,
                        pdf_file,
                        caption="📄 Политика конфиденциальности"
                    )
            self.bot.answer_callback_query(call.id)
    
    def handle_buy(self, message):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: buy в {message.chat.type} (ID: {message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        user_id = message.from_user.id
        
        if not self.check_privacy_consent(user_id):
            self.bot.send_message(
                message.chat.id,
                "❌ Для покупки курса необходимо согласие на обработку персональных данных.\n\n"
                "Нажмите /start для принятия согласия",
                parse_mode='HTML'
            )
            return
        
        # Проверяем, есть ли уже доступ
        course_access = self.db.get_course_access(user_id)
        if course_access:
            purchase_date = datetime.fromisoformat(course_access[2])
            
            self.bot.send_message(
                message.chat.id,
                f"✅ <b>У вас уже есть доступ к курсу!</b>\n\n"
                f"🎬 <b>Курс:</b> «7 завтраков от Шефа»\n"
                f"📅 <b>Приобретен:</b> {purchase_date.strftime('%d.%m.%Y')}\n"
                f"🔗 <b>Ссылка на курс:</b>\n{config.Config.COURSE_LINK}\n\n"
                f"<i>Приятного обучения! 🍳</i>",
                parse_mode='HTML'
            )
            return
        
        # Предлагаем купить
        markup = buttons.Buttons.confirm_purchase()
        self.bot.send_message(
            message.chat.id,
            "🎬 <b>Видео-курс «7 завтраков от Шефа»</b>\n\n"
            "💰 <b>Стоимость:</b> 3 000 рублей\n"
            "📅 <b>Доступ:</b> ПОЖИЗНЕННЫЙ\n\n"
            "📚 <b>Что внутри:</b>\n"
            "• 7 профессиональных видеоуроков\n"
            "Готовы освоить идеальные завтраки?",
            reply_markup=markup,
            parse_mode='HTML'
        )
    
    def handle_about_course(self, message):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: about_course в {message.chat.type} (ID: {message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        """О курсе - с фото и текстом"""
        try:
            # Сначала отправляем фото курса
            self.bot.send_photo(
                message.chat.id,
                open(config.Config.COURSE_PHOTO_PATH, 'rb'),
                caption="🎬 <b>«7 завтраков от Шефа»</b>\n\nВаш путь к идеальным утрам начинается здесь!",
                parse_mode='HTML'
            )
        except Exception as e:
            print(f"Ошибка отправки фото курса: {e}")
        
        # Затем отправляем текст курса
        self.bot.send_message(
            message.chat.id,
            "🍳 <b>Устали от однообразных завтраков?</b>\n\n"
            "Забудьте о скучной овсянке и бутербродах. «7 завтраков от Шефа» - это готовые решения для идеального утра: "
            "быстрые, эффектные и невероятно вкусные блюда, которые впечатлят вас и ваших близких. "
            "Готовьте как профессионал с понедельника по воскресенье.\n\n"
            
            "🌟 <b>В видео-курсе «7 завтраков от Шефа»</b> я собрал неделю потрясающих идей — "
            "изысканных, вкусных и сытных блюд для начала идеального дня.\n\n"
            
            "🎯 <b>Что вы получите:</b>\n\n"
            "✅ <b>7 профессиональных видеоуроков</b> - пошаговые рецепты с объяснением каждой техники\n"
            "✅ <b>Экспертные техники</b> - секреты и фишки, которые используют шеф-повара\n"
            "✅ <b>Готовые решения</b> - идеальные блюда на каждый день недели\n"
            "✅ <b>Экономию времени</b> - все рецепты адаптированы для домашней кухни\n"
            "✅ <b>Вдохновение</b> - научитесь создавать не просто еду, а кулинарные эмоции\n\n"
            
            "📅 <b>Программа курса:</b>\n\n"
            "1. <b>Понедельник:</b> Зеленая греча с пармезаном, авокадо и яйцом пашот\n"
            "2. <b>Вторник:</b> Рисовая каша на кокосовом молоке с манго\n"
            "3. <b>Среда:</b> Шакшука от Шефа Лебедева\n"
            "4. <b>Четверг:</b> Тост с авокадо и лососем «Гравлакс»\n"
            "5. <b>Пятница:</b> Кабачковые оладьи со шпинатом и креветками\n"
            "6. <b>Суббота:</b> Блины с говяжьим языком и капустой Ким Чи\n"
            "7. <b>Воскресенье:</b> Сырники с вяленой клюквой и вишневым кремом\n\n"
            
            "🔓 <b>Дополнительные знания:</b>\n"
            "Также вы узнаете секрет идеальных яиц пашот, способы засолки рыбы, основы грамотных заготовок "
            "в домашних условиях и все тонкости приготовления данных блюд.\n\n"
            
            "💰 <b>Инвестиция в ваш комфорт:</b> 3 000 рублей\n"
            "📅 <b>Доступ:</b> ПОЖИЗНЕННЫЙ\n\n"
            
            "<i>Освойте техники и фишки от профессионала, чтобы каждый ваш завтрак был маленьким кулинарным шедевром. "
            "Эстетика, вкус и удовольствие от процесса гарантированы!</i>",
            parse_mode='HTML',
            reply_markup=buttons.Buttons.buy_course_button()
        )
    
    def handle_about_chef(self, message):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: about_chef в {message.chat.type} (ID: {message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        """О Шефе"""
        try:
            self.bot.send_photo(
                message.chat.id,
                open(config.Config.CHEF_PHOTO_PATH, 'rb'),
                caption=(
                    "👨‍🍳 <b>Дмитрий Лебедев</b>\n\n"
                    "• Шеф-повар с 20-летним опытом\n"
                    "• Автор кулинарных мастер-классов\n"
                    "• Создатель курса «7 завтраков от Шефа»\n"
                    "• Участник Битвы Шефов\n\n"
                    "<b>«Многие думают, что идеальный завтрак требует часов у плиты. "
                    "Я научу вас готовить потрясающие блюда за 20-30 минут!»</b>\n\n"
                    "Подписывайтесь в соцсетях:"
                ),
                parse_mode='HTML',
                reply_markup=buttons.Buttons.social_links()
            )
        except Exception as e:
            print(f"Ошибка отправки фото шефа: {e}")
    
    def handle_my_course(self, message):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: my_course в {message.chat.type} (ID: {message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        user_id = message.from_user.id
        
        if not self.check_privacy_consent(user_id):
            self.bot.send_message(
                message.chat.id,
                "❌ Для просмотра информации о курсе необходимо согласие на обработку данных.",
                parse_mode='HTML'
            )
            return
        
        course_access = self.db.get_course_access(user_id)
        
        if course_access:
            purchase_date = datetime.fromisoformat(course_access[2])
            
            self.bot.send_message(
                message.chat.id,
                f"✅ <b>Доступ к курсу активен!</b>\n\n"
                f"🎬 <b>Курс:</b> «7 завтраков от Шефа»\n"
                f"📅 <b>Приобретен:</b> {purchase_date.strftime('%d.%m.%Y')}\n"
                f"📅 <b>Доступ:</b> ПОЖИЗНЕННЫЙ\n\n"
                f"🔗 <b>Ссылка на курс:</b>\n{config.Config.COURSE_LINK}\n\n"
                f"<i>Приступайте к обучению и создавайте кулинарные шедевры! 🍳</i>",
                parse_mode='HTML'
            )
        else:
            self.bot.send_message(
                message.chat.id,
                "❌ <b>У вас нет доступа к курсу.</b>\n\n"
                "Приобретите курс «7 завтраков от Шефа» всего за 3 000 рублей!\n\n"
                "Для покупки нажмите: /buy",
                parse_mode='HTML'
            )
    
    def handle_purchase_callback(self, call):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if call.message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: purchase_callback в {call.message.chat.type} (ID: {call.message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        user_id = call.from_user.id
        
        if call.data == 'buy_course' or call.data == 'confirm_buy':
            # Просим email для чека
            self.bot.send_message(
                call.message.chat.id,
                "📧 <b>Для формирования чека нужен ваш email.</b>\n\n"
                "Отправьте ваш email сообщением:",
                parse_mode='HTML'
            )
            self.bot.register_next_step_handler(call.message, lambda m: self.process_email_for_payment(m, user_id))
            
        elif call.data == 'cancel_buy':
            self.bot.edit_message_text(
                "❌ Покупка отменена.",
                call.message.chat.id,
                call.message.message_id
            )
        
        self.bot.answer_callback_query(call.id)
    
    def process_email_for_payment(self, message, user_id):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: email в {message.chat.type} (ID: {message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        email = message.text.strip()
        
        if '@' not in email or '.' not in email:
            self.bot.send_message(user_id, "❌ Неверный формат email. Попробуйте еще раз /buy")
            return
        
        # Создаем платеж
        description = "Видео-курс «7 завтраков от Шефа» (пожизненный доступ)"
        
        try:
            payment = self.yookassa.create_payment(
                user_id=user_id,
                amount=config.Config.COURSE_PRICE,
                description=description,
                email=email
            )
        except Exception as e:
            self.bot.send_message(user_id, f"❌ Ошибка создания платежа: {e}")
            return
        
        # Сохраняем в БД
        self.db.add_payment(
            payment['id'],
            user_id,
            config.Config.COURSE_PRICE,
            payment['status']
        )
        
        # Отправляем ссылку на оплату
        markup = buttons.Buttons.payment_methods(
            payment['confirmation_url'],
            payment['id']
        )
        
        self.bot.send_message(
            user_id,
            f"💰 <b>Сумма к оплате:</b> {config.Config.COURSE_PRICE} руб\n"
            f"📧 <b>Чек будет отправлен на:</b> {email}\n"
            f"📅 <b>Доступ:</b> ПОЖИЗНЕННЫЙ\n\n"
            "1. Нажмите '💳 Оплатить'\n"
            "2. Оплатите на сайте ЮKassa\n"
            "3. Вернитесь в бот и нажмите '✅ Я оплатил'\n\n"
            "<i>Платеж проверяется автоматически в течение 5 минут.</i>",
            reply_markup=markup,
            parse_mode='HTML'
        )
    
    def handle_check_payment(self, call):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if call.message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: check_payment в {call.message.chat.type} (ID: {call.message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        user_id = call.from_user.id
        payment_id = call.data.split('_')[1]
        
        if not self.check_privacy_consent(user_id):
            self.bot.answer_callback_query(
                call.id,
                "❌ Для обработки платежа необходимо согласие на обработку данных",
                show_alert=True
            )
            return
        
        payment_info = self.yookassa.check_payment(payment_id)
        
        if 'error' in payment_info:
            self.bot.answer_callback_query(
                call.id,
                "❌ Ошибка проверки платежа",
                show_alert=True
            )
            return
        
        status = payment_info.get('status')
        
        if status == 'succeeded':
            result = self.process_successful_payment(user_id, payment_id)
            
            self.bot.edit_message_text(
                chat_id=user_id,
                message_id=call.message.message_id,
                text=result,
                parse_mode='HTML'
            )
        
        elif status == 'pending':
            self.bot.answer_callback_query(
                call.id,
                "⏳ Оплата еще не поступила. Подождите или попробуйте позже.",
                show_alert=True
            )
        elif status == 'canceled':
            self.bot.edit_message_text(
                chat_id=user_id,
                message_id=call.message.message_id,
                text="❌ Оплата отменена."
            )
    
    def handle_text_messages(self, message):
        # ЖЕСТКАЯ ПРОВЕРКА - только приватные чаты
        if message.chat.type != 'private':
            print(f"🚫 ЗАПРЕЩЕНО: text в {message.chat.type} (ID: {message.chat.id})")
            # НИЧЕГО не отправляем в ответ
            return
            
        user_id = message.from_user.id
        privacy_status = self.check_privacy_consent(user_id)
        
        if privacy_status is None or not privacy_status:
            self.ask_privacy_consent(message.chat.id)
    
    def send_notification(self, user_id, message):
        """Безопасная отправка сообщения только пользователю"""
        try:
            # Проверяем, что это ID пользователя, а не канала
            if user_id > 0:  # ID пользователей положительные, каналы/группы отрицательные
                self.bot.send_message(user_id, message, parse_mode='HTML')
            else:
                print(f"Попытка отправить в канал {user_id}, пропускаем")
        except Exception as e:
            print(f"Ошибка отправки: {e}")
        
    def run(self):
        print("=" * 50)
        print("🤖 Бот: «7 завтраков от Шефа»")
        print(f"💰 Цена курса: {config.Config.COURSE_PRICE} рублей")
        print(f"📅 Доступ: ПОЖИЗНЕННЫЙ")
        print("=" * 50)
        print("Бот запущен!")
        print("• Продажа видео-курса")
        print("• Пожизненный доступ")
        print("• Автопроверка платежей")
        print("=" * 50)
        
        self.bot.polling(none_stop=True, interval=0, timeout=60)
