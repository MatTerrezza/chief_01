import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Бот
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    
    # ЮKassa
    YOOKASSA_SHOP_ID = os.getenv('YOOKASSA_SHOP_ID')
    YOOKASSA_SECRET_KEY = os.getenv('YOOKASSA_SECRET_KEY')
    
    # Админ
    ADMIN_ID = os.getenv('ADMIN_ID')
    ADMIN_CONTACT = os.getenv('ADMIN_CONTACT')
    
    # Цена курса - пожизненный доступ
    COURSE_PRICE = 3000  # Рублей
    
    # Файлы
    PRIVACY_PDF_PATH = os.getenv('PRIVACY_PDF_PATH')
    CHEF_PHOTO_PATH = os.getenv('CHEF_PHOTO_PATH')
    WELCOME_PHOTO_PATH = os.getenv('WELCOME_PHOTO_PATH')
    COURSE_PHOTO_PATH = os.getenv('COURSE_PHOTO_PATH')
    
    # Ссылка на курс (после покупки)
    COURSE_LINK = os.getenv('COURSE_LINK')
