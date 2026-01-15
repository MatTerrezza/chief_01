from bot import CourseBot
import config
import logging
import sys
import os
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def check_privacy_pdf():
    """Проверка наличия PDF файла с политикой"""
    if not os.path.exists(config.Config.PRIVACY_PDF_PATH):
        print(f"⚠️ Файл {config.Config.PRIVACY_PDF_PATH} не найден")
        return False
    return True

def main():
    """Основная функция запуска"""
    try:
        # Проверка конфигурации
        required_vars = [
            ('BOT_TOKEN', config.Config.BOT_TOKEN),
            ('YOOKASSA_SHOP_ID', config.Config.YOOKASSA_SHOP_ID),
            ('YOOKASSA_SECRET_KEY', config.Config.YOOKASSA_SECRET_KEY),
            ('ADMIN_ID', config.Config.ADMIN_ID)
        ]
        
        missing = [name for name, value in required_vars if not value]
        if missing:
            print(f"❌ Ошибка: отсутствуют обязательные настройки: {', '.join(missing)}")
            return
        
        check_privacy_pdf()
        
        print("=" * 50)
        print("🤖 Бот для продажи курса")
        print("🎬 «7 завтраков от Шефа»")
        print(f"💰 Цена: {config.Config.COURSE_PRICE} рублей")
        print("=" * 50)
        print("Бот запускается...")
        print("• Главное меню с 3 кнопками")
        print("• Продажа единого курса")
        print("• Автопроверка платежей")
        print("=" * 50)
        
        restart_count = 0
        max_restart_count = 1000
        
        while restart_count < max_restart_count:
            try:
                restart_count += 1
                if restart_count > 1:
                    wait_time = min(30 * (restart_count - 1), 300)
                    print(f"\n🔄 Перезапуск #{restart_count} через {wait_time} секунд...")
                    time.sleep(wait_time)
                
                print(f"\n🚀 Запуск бота (попытка #{restart_count})...")
                
                bot = CourseBot()
                bot.run()
                
            except KeyboardInterrupt:
                print("\n\n👋 Бот остановлен пользователем")
                break
                
            except Exception as e:
                print(f"\n❌ Ошибка: {e}")
                
                if restart_count >= max_restart_count:
                    print(f"\n⚠️ Достигнут лимит перезапусков.")
                    break
                
                time.sleep(10)
                
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
