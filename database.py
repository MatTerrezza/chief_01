import sqlite3
from datetime import datetime
import threading

class Database:
    def __init__(self, db_file='course_sales.db'):
        self.db_file = db_file
        self.conn = sqlite3.connect(
            db_file, 
            check_same_thread=False,
            timeout=30.0
        )
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        self.create_tables()
    
    def get_cursor(self):
        return self.conn.cursor()
    
    def create_tables(self):
        with self.lock:
            cursor = self.get_cursor()
            # Таблица пользователей
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                privacy_accepted BOOLEAN DEFAULT NULL,
                privacy_accepted_date TIMESTAMP
            )
            ''')
            
            # Таблица покупок курса - БЕЗ СРОКА ИСТЕЧЕНИЯ
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS course_purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                purchase_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                active BOOLEAN DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
            ''')
            
            # Таблица платежей
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                id TEXT PRIMARY KEY,
                user_id INTEGER,
                amount REAL,
                currency TEXT DEFAULT 'RUB',
                status TEXT DEFAULT 'pending',
                product_name TEXT DEFAULT '7 завтраков от Шефа',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
            ''')
            
            self.conn.commit()
    
    def add_user(self, user_id, username=None, first_name=None, last_name=None):
        try:
            with self.lock:
                cursor = self.get_cursor()
                
                cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
                if cursor.fetchone():
                    return True
                
                cursor.execute('''
                INSERT INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
                ''', (user_id, username, first_name, last_name))
                
                self.conn.commit()
                return True
                
        except Exception as e:
            print(f"Ошибка при добавлении пользователя: {e}")
            return False
    
    def update_privacy_consent(self, user_id, accepted=True):
        with self.lock:
            cursor = self.get_cursor()
            accepted_date = datetime.now().isoformat() if accepted else None
            cursor.execute('''
            UPDATE users 
            SET privacy_accepted = ?, privacy_accepted_date = ?
            WHERE user_id = ?
            ''', (1 if accepted else 0, accepted_date, user_id))
            self.conn.commit()
    
    def get_privacy_status(self, user_id):
        with self.lock:
            cursor = self.get_cursor()
            cursor.execute('SELECT privacy_accepted FROM users WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            
            if result:
                privacy_value = result[0]
                if privacy_value is None:
                    return None
                elif privacy_value == 0:
                    return False
                elif privacy_value == 1:
                    return True
                else:
                    return bool(privacy_value)
            return None
    
    def add_course_purchase(self, user_id):
        """Добавление покупки курса - ПОЖИЗНЕННЫЙ ДОСТУП"""
        with self.lock:
            cursor = self.get_cursor()
            
            # Проверяем, не покупал ли уже
            cursor.execute('SELECT id FROM course_purchases WHERE user_id = ? AND active = 1', (user_id,))
            if cursor.fetchone():
                return True  # Уже есть доступ
            
            cursor.execute('''
                INSERT INTO course_purchases (user_id, purchase_date, active)
                VALUES (?, datetime('now'), 1)
            ''', (user_id,))
            
            self.conn.commit()
            return True
    
    def get_course_access(self, user_id):
        """Проверка доступа к курсу - только активные записи"""
        with self.lock:
            cursor = self.get_cursor()
            cursor.execute('''
            SELECT * FROM course_purchases 
            WHERE user_id = ? AND active = 1
            ORDER BY purchase_date DESC LIMIT 1
            ''', (user_id,))
            return cursor.fetchone()
    
    def add_payment(self, payment_id, user_id, amount, status):
        with self.lock:
            cursor = self.get_cursor()
            cursor.execute('''
            INSERT OR REPLACE INTO payments (id, user_id, amount, status)
            VALUES (?, ?, ?, ?)
            ''', (payment_id, user_id, amount, status))
            self.conn.commit()
    
    def update_payment_status(self, payment_id, status):
        with self.lock:
            cursor = self.get_cursor()
            try:
                cursor.execute('UPDATE payments SET status = ? WHERE id = ?', (status, payment_id))
                self.conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Ошибка обновления статуса платежа: {e}")
                return False
    
    def get_payment(self, payment_id):
        with self.lock:
            cursor = self.get_cursor()
            cursor.execute('SELECT * FROM payments WHERE id = ?', (payment_id,))
            return cursor.fetchone()
    
    def get_pending_payments(self):
        with self.lock:
            cursor = self.get_cursor()
            cursor.execute('''
            SELECT * FROM payments 
            WHERE status IN ('pending', 'waiting_for_capture')
            AND created_at > datetime('now', '-2 hours')
            ''')
            return cursor.fetchall()
    
    def get_statistics(self):
        with self.lock:
            cursor = self.get_cursor()
            cursor.execute('SELECT COUNT(*) FROM users')
            total_users = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM course_purchases WHERE active = 1')
            course_purchases = cursor.fetchone()[0]
            
            cursor.execute('SELECT SUM(amount) FROM payments WHERE status = "succeeded"')
            total_revenue = cursor.fetchone()[0] or 0
            
            return {
                'total_users': total_users,
                'course_purchases': course_purchases,
                'total_revenue': total_revenue
            }
    
    def close(self):
        with self.lock:
            self.conn.close()
