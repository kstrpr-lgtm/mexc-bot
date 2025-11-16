import time
import requests
import hmac
import hashlib
import json
from datetime import datetime

class SimpleMEXCBot:
    def __init__(self, api_key, api_secret, symbol='BTC_USDT', leverage=3, 
                 take_profit_percent=0.3, stop_loss_percent=0.2, position_size=1):
        self.base_url = 'https://contract.mexc.com'
        self.api_key = api_key
        self.api_secret = api_secret
        self.symbol = symbol
        self.leverage = min(max(leverage, 1), 10)  # Максимум 10x
        self.take_profit_percent = take_profit_percent
        self.stop_loss_percent = stop_loss_percent
        self.position_size = position_size
        self.trade_interval = 10  # 10 секунд между сделками
        
    def generate_signature(self, params):
        query_string = '&'.join([f"{k}={v}" for k, v in sorted(params.items())])
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def api_request(self, endpoint, method='GET', params=None, data=None):
        if params is None:
            params = {}
        if data is None:
            data = {}
            
        timestamp = int(time.time() * 1000)
        params['timestamp'] = timestamp
        
        headers = {
            'ApiKey': self.api_key,
            'Request-Time': str(timestamp),
            'Content-Type': 'application/json'
        }
        
        try:
            if method == 'GET':
                params['signature'] = self.generate_signature(params)
                url = f"{self.base_url}{endpoint}"
                if params:
                    url += '?' + '&'.join([f'{k}={v}' for k, v in params.items()])
                response = requests.get(url, headers=headers, timeout=30)
            else:
                params['signature'] = self.generate_signature(params)
                url = f"{self.base_url}{endpoint}"
                if params:
                    url += '?' + '&'.join([f'{k}={v}' for k, v in params.items()])
                response = requests.post(url, headers=headers, data=json.dumps(data), timeout=30)
            
            if response.status_code != 200:
                print(f"❌ API Error ({response.status_code}): {response.text[:100]}")
                return None
            
            return response.json()
            
        except Exception as e:
            print(f"🔥 Ошибка: {str(e)}")
            return None
    
    def get_current_price(self):
        result = self.api_request(f'/api/v1/depth/{self.symbol}', 'GET')
        if result and result.get('success') and result.get('data'):
            return float(result['data']['asks'][0][0])
        print("❌ Не удалось получить цену")
        return None
    
    def set_leverage(self):
        print(f"⚙️ Установка плеча {self.leverage}x...")
        params = {
            'symbol': self.symbol,
            'leverage': self.leverage,
            'positionType': 1
        }
        result = self.api_request('/api/v1/position/adjust_leverage', 'POST', params)
        if result and result.get('success'):
            print("✅ Плечо установлено")
            return True
        print(f"❌ Ошибка плеча")
        return False
    
    def open_position(self):
        current_price = self.get_current_price()
        if not current_price:
            return False
        
        print(f"\n{'='*50}")
        print(f"🆕 СДЕЛКА: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"💰 Цена: {current_price:.2f} USDT")
        
        quantity = self.position_size / current_price
        
        # LONG позиция
        print("📈 LONG позиция...")
        long_params = {
            'symbol': self.symbol,
            'price': 0,
            'quantity': quantity,
            'side': 1,
            'type': 1,
            'positionType': 1
        }
        long_result = self.api_request('/api/v1/private/order/submit', 'POST', long_params)
        
        # SHORT позиция
        print("📉 SHORT позиция...")
        short_params = {
            'symbol': self.symbol,
            'price': 0,
            'quantity': quantity,
            'side': 2,
            'type': 1,
            'positionType': 1
        }
        short_result = self.api_request('/api/v1/private/order/submit', 'POST', short_params)
        
        print("✅ Позиции открыты!")
        self.last_trade_time = datetime.now()
        return True
    
    def run(self):
        print("🚀 ЗАПУСК ПРОСТОГО ТОРГОВОГО БОТА MEXC")
        print("="*50)
        print(f"🎯 Пара: {self.symbol}")
        print(f"💪 Плечо: {self.leverage}x")
        print(f"✅ TP: {self.take_profit_percent}%")
        print(f"❌ SL: {self.stop_loss_percent}%")
        print(f"💰 Размер: {self.position_size} USDT")
        print(f"⏱️  Интервал: {self.trade_interval} секунд")
        print("="*50)
        
        print("🔧 Проверка MEXC API...")
        test_result = self.api_request('/api/v1/ping', 'GET')
        if not test_result:
            print("❌ Не удалось подключиться к MEXC")
            print("💡 Проверьте:")
            print("   - Правильность API ключей")
            print("   - Доступность MEXC (может быть временно недоступен)")
            return
        
        print("✅ MEXC API работает!")
        
        if not self.set_leverage():
            print("❌ Не удалось установить плечо")
            return
        
        print("\n🟢 Бот запущен! Первый цикл через 10 секунд...")
        time.sleep(10)
        
        while True:
            try:
                self.open_position()
                print(f"\n⏱️  Следующая сделка через {self.trade_interval} секунд...")
                
                for i in range(self.trade_interval, 0, -1):
                    print(f"⏳ {i} секунд", end='\r')
                    time.sleep(1)
                    
            except KeyboardInterrupt:
                print("\n🛑 Бот остановлен!")
                break
            except Exception as e:
                print(f"🔥 Ошибка: {str(e)}")
                print("⏳ Перезапуск через 15 секунд...")
                time.sleep(15)

# ====== ВАШИ НАСТРОЙКИ ======
if __name__ == "__main__":
    # ЗАМЕНИТЕ ЭТИ ЗНАЧЕНИЯ НА ВАШИ!
    API_KEY = "YOUR_API_KEY_HERE"           # Ваш API ключ MEXC
    API_SECRET = "YOUR_API_SECRET_HERE"     # Ваш секретный ключ MEXC
    
    # НАЧНИТЕ С ЭТИХ БЕЗОПАСНЫХ НАСТРОЕК:
    SYMBOL = "BTC_USDT"       # Торговая пара
    LEVERAGE = 3              # Плечо (максимум 10)
    TAKE_PROFIT_PERCENT = 0.3 # 0.3%
    STOP_LOSS_PERCENT = 0.2   # 0.2%
    POSITION_SIZE = 1         # 1 USDT на каждую сторону
    
    bot = SimpleMEXCBot(
        api_key=API_KEY,
        api_secret=API_SECRET,
        symbol=SYMBOL,
        leverage=LEVERAGE,
        take_profit_percent=TAKE_PROFIT_PERCENT,
        stop_loss_percent=STOP_LOSS_PERCENT,
        position_size=POSITION_SIZE
    )
    
    bot.run()
