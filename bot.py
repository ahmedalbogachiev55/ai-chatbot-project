import requests
import json
import uuid
import time
from datetime import datetime
import threading

# ============= ВАШИ ДАННЫЕ =============
# Токен от BotFather в Telegram
TELEGRAM_BOT_TOKEN = "8779400485:AAGfuGn0Whe1IGTbKpmYBmofyoxSd6ZD6Nc"

# Данные GigaChat (текст)
GIGACHAT_AUTH_KEY = "MDE5ZGZjNjMtY2UwYS03YTFkLTk2ZGEtZjhkOTc2NmNkYTZlOjRiNmJhMDUxLTFjZTctNDk2NC1hOWI0LWM0NmJhZmE4ODNhZg=="
GIGACHAT_SCOPE = "GIGACHAT_API_PERS"

# Данные SaluteSpeech (голос)
SALUTE_AUTH_KEY = "MDE5ZGZjNjQtYmYzMC03ODFhLWI0YjEtMzljMDhjMTZiNjJhOjY1YTFhMzk1LWFiNTktNGRhOC1hNmU5LTdkNWZhZWVkYWE2Mg=="
SALUTE_SCOPE = "SALUTE_SPEECH_PERS"
# =======================================

class TelegramAIBot:
    def __init__(self):
        self.token = TELEGRAM_BOT_TOKEN
        self.giga_token = None
        self.salute_token = None
        self.user_histories = {}
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        
    def get_giga_token(self):
        """Получение токена GigaChat"""
        url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json',
            'RqUID': str(uuid.uuid4()),
            'Authorization': f'Basic {GIGACHAT_AUTH_KEY}'
        }
        data = {'scope': GIGACHAT_SCOPE}
        
        try:
            response = requests.post(url, headers=headers, data=data, verify=False)
            if response.status_code == 200:
                self.giga_token = response.json()['access_token']
                print(f"✅ [{datetime.now().strftime('%H:%M:%S')}] Токен GigaChat получен")
                
                # Обновляем токен каждые 20 минут
                threading.Timer(1200, self.refresh_giga_token).start()
                return True
            else:
                print(f"❌ Ошибка GigaChat: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Ошибка GigaChat: {e}")
            return False
    
    def refresh_giga_token(self):
        """Обновление токена GigaChat"""
        print("🔄 Обновляем токен GigaChat...")
        self.get_giga_token()
    
    def get_salute_token(self):
        """Получение токена SaluteSpeech"""
        url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json',
            'RqUID': str(uuid.uuid4()),
            'Authorization': f'Basic {SALUTE_AUTH_KEY}'
        }
        data = {'scope': SALUTE_SCOPE}
        
        try:
            response = requests.post(url, headers=headers, data=data, verify=False)
            if response.status_code == 200:
                self.salute_token = response.json()['access_token']
                print(f"✅ [{datetime.now().strftime('%H:%M:%S')}] Токен SaluteSpeech получен")
                
                # Обновляем токен каждые 20 минут
                threading.Timer(1200, self.refresh_salute_token).start()
                return True
            else:
                print(f"❌ Ошибка SaluteSpeech: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Ошибка SaluteSpeech: {e}")
            return False
    
    def refresh_salute_token(self):
        """Обновление токена SaluteSpeech"""
        print("🔄 Обновляем токен SaluteSpeech...")
        self.get_salute_token()
    
    def ask_gigachat(self, user_text, user_id):
        """Отправка вопроса в GigaChat"""
        if not self.giga_token:
            if not self.get_giga_token():
                return "⚠️ Сервис временно недоступен. Попробуйте позже."
        
        url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
        
        # Получаем историю пользователя
        if user_id not in self.user_histories:
            self.user_histories[user_id] = []
        
        history = self.user_histories[user_id]
        
        # Добавляем сообщение пользователя
        history.append({"role": "user", "content": user_text})
        
        # Ограничиваем историю 20 сообщениями
        if len(history) > 20:
            history = history[-20:]
            self.user_histories[user_id] = history
        
        payload = {
            "model": "GigaChat",
            "messages": history,
            "temperature": 0.7,
            "max_tokens": 1000
        }
        
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {self.giga_token}'
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload, verify=False)
            
            if response.status_code == 200:
                answer = response.json()['choices'][0]['message']['content']
                # Сохраняем ответ
                history.append({"role": "assistant", "content": answer})
                self.user_histories[user_id] = history
                return answer
            elif response.status_code == 401:
                # Токен истек, обновляем
                self.get_giga_token()
                return self.ask_gigachat(user_text, user_id)
            else:
                return f"❌ Ошибка: {response.status_code}"
        except Exception as e:
            return f"❌ Ошибка: {e}"
    
    def recognize_voice(self, file_id):
        """Распознавание голосового сообщения через SaluteSpeech"""
        if not self.salute_token:
            if not self.get_salute_token():
                return None
        
        try:
            # 1. Получаем информацию о файле
            file_info_url = f"{self.base_url}/getFile"
            file_params = {'file_id': file_id}
            file_response = requests.get(file_info_url, params=file_params)
            
            if not file_response.json().get('ok'):
                print("❌ Не удалось получить информацию о файле")
                return None
            
            file_path = file_response.json()['result']['file_path']
            
            # 2. Скачиваем аудио файл
            file_url = f"https://api.telegram.org/file/bot{self.token}/{file_path}"
            audio_response = requests.get(file_url)
            audio_data = audio_response.content
            
            print(f"📥 Скачано аудио: {len(audio_data)} байт")
            
            # 3. Отправляем в SaluteSpeech с ПРАВИЛЬНЫМ Content-Type
            url = "https://smartspeech.sber.ru/rest/v1/speech:recognize"
            
            # Правильный заголовок для OGG Opus
            headers = {
                'Authorization': f'Bearer {self.salute_token}',
                'Content-Type': 'audio/ogg;codecs=opus'  # Указываем кодек
            }
            
            response = requests.post(url, headers=headers, data=audio_data, verify=False)
            
            print(f"📡 Статус ответа: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Распознано успешно")
                
                if 'result' in result and result['result']:
                    recognized_text = result['result'][0]
                    print(f"📝 Текст: {recognized_text}")
                    return recognized_text
                else:
                    print(f"❌ Нет текста в ответе: {result}")
                    return None
                    
            elif response.status_code == 400:
                print(f"❌ Ошибка 400: {response.text}")
                return None
                
            elif response.status_code == 401:
                print("🔄 Токен истек, обновляем...")
                self.get_salute_token()
                return self.recognize_voice(file_id)
            else:
                print(f"❌ Ошибка {response.status_code}: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Ошибка при распознавании: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def send_message(self, chat_id, text):
        """Отправка сообщения в Telegram"""
        url = f"{self.base_url}/sendMessage"
        payload = {
            'chat_id': chat_id,
            'text': text,
            'parse_mode': 'HTML'
        }
        
        try:
            response = requests.post(url, json=payload)
            return response.json()
        except Exception as e:
            print(f"Ошибка отправки: {e}")
            return None
    
    def send_typing_action(self, chat_id):
        """Показываем, что бот печатает"""
        url = f"{self.base_url}/sendChatAction"
        payload = {
            'chat_id': chat_id,
            'action': 'typing'
        }
        try:
            requests.post(url, json=payload)
        except:
            pass
    
    def clear_history(self, user_id):
        """Очистка истории пользователя"""
        if user_id in self.user_histories:
            self.user_histories[user_id] = []
            return "✅ История диалога очищена!"
        return "📭 История и так пуста"
    
    def get_help(self):
        """Справка по командам"""
        return """
🤖 <b>GigaChat Бот - ИИ помощник</b>

<b>Возможности:</b>
• 💬 Общение с нейросетью GigaChat
• 🎤 Распознавание голосовых сообщений
• 🧠 Контекст диалога (помнит последние сообщения)

<b>Доступные команды:</b>
/start - Начать общение
/help - Показать эту справку
/clear - Очистить историю диалога
/about - О боте

<b>Как использовать:</b>
• Отправьте <b>текстовое сообщение</b> - получите ответ
• Отправьте <b>голосовое сообщение</b> - бот распознает и ответит

<b>Примеры:</b>
• "Расскажи о искусственном интеллекте"
• "Напиши короткий стих про весну"
• "Как приготовить яичницу?"
• (Голосом) "Какая сегодня погода?"

<b>Особенности:</b>
• Бесплатный доступ через API Сбера
• Работает 24/7
• Поддерживает русский и другие языки
        """
    
    def handle_message(self, message):
        """Обработка входящего сообщения"""
        chat_id = message.get('chat', {}).get('id')
        user_id = message.get('from', {}).get('id')
        username = message.get('from', {}).get('username', 'Пользователь')
        
        if not chat_id:
            return
        
        # Обработка текстовых сообщений
        if 'text' in message:
            text = message.get('text', '')
            print(f"📩 [{datetime.now().strftime('%H:%M:%S')}] {username} [текст]: {text[:50]}...")
            
            # Обработка команд
            if text == '/start':
                welcome = f"""
👋 <b>Здравствуйте, {username}!</b>

Я бот на основе нейросети <b>GigaChat</b> от Сбера.

<b>Что я умею:</b>
• Отвечать на текстовые вопросы
• Распознавать голосовые сообщения
• Поддерживать диалог

Отправьте /help для списка команд или просто напишите мне!
                """
                self.send_message(chat_id, welcome)
                
            elif text == '/help':
                self.send_message(chat_id, self.get_help())
                
            elif text == '/clear':
                response = self.clear_history(user_id)
                self.send_message(chat_id, response)
                
            elif text == '/about':
                about = """
<b>🤖 GigaChat Telegram Бот</b>

<b>Версия:</b> 2.0 (с поддержкой голоса)
<b>Модель:</b> GigaChat (Сбер)
<b>Распознавание:</b> SaluteSpeech (Сбер)
<b>Автор:</b> Учебный проект по ИИ

<b>Технологии:</b>
• Нейросетевая модель GigaChat
• Распознавание речи SaluteSpeech
• Telegram Bot API

<i>Бот создан в рамках учебного проекта</i>
                """
                self.send_message(chat_id, about)
                
            elif text.startswith('/'):
                self.send_message(chat_id, "❌ Неизвестная команда. Используйте /help")
                
            else:
                # Обычное текстовое сообщение
                self.send_typing_action(chat_id)
                response = self.ask_gigachat(text, user_id)
                self.send_message(chat_id, response)
        
        # Обработка голосовых сообщений
        elif 'voice' in message:
            print(f"🎤 [{datetime.now().strftime('%H:%M:%S')}] {username} отправил голосовое")
            
            # Показываем, что бот обрабатывает
            self.send_typing_action(chat_id)
            
            # Отправляем промежуточное сообщение
            self.send_message(chat_id, "🎧 Распознаю голосовое сообщение...")
            
            # Получаем file_id голосового
            file_id = message['voice']['file_id']
            
            # Распознаем речь
            recognized_text = self.recognize_voice(file_id)
            
            if recognized_text:
                # Отправляем распознанный текст
                self.send_message(chat_id, f"📝 <i>Вы сказали:</i> {recognized_text}")
                
                # Получаем ответ от GigaChat
                self.send_typing_action(chat_id)
                self.send_message(chat_id, "🤔 Думаю над ответом...")
                
                response = self.ask_gigachat(recognized_text, user_id)
                self.send_message(chat_id, f"🤖 <b>Ответ:</b>\n\n{response}")
            else:
                self.send_message(chat_id, "❌ Не удалось распознать голосовое сообщение. Попробуйте говорить чётче или отправьте текст.")
    
    def run(self):
        """Запуск бота"""
        print("="*50)
        print("🤖 Telegram Бот (Текст + Голос) запускается...")
        print("="*50)
        
        # Получаем токены
        print("🔄 Получение токенов...")
        if not self.get_giga_token():
            print("❌ Не удалось подключиться к GigaChat")
            print("Проверьте ключи авторизации")
            return
        
        if not self.get_salute_token():
            print("⚠️ Голосовые сообщения будут недоступны")
        else:
            print("🎤 Голосовые сообщения поддерживаются!")
        
        print(f"\n✅ Бот успешно запущен!")
        print(f"📱 Найдите бота в Telegram: @ваш_бот_username")
        print("="*50)
        print("Нажмите Ctrl+C для остановки\n")
        
        # Long polling
        offset = None
        
        while True:
            try:
                url = f"{self.base_url}/getUpdates"
                params = {'timeout': 30, 'offset': offset}
                
                response = requests.get(url, params=params)
                updates = response.json()
                
                if updates.get('ok') and updates.get('result'):
                    for update in updates['result']:
                        if 'message' in update:
                            self.handle_message(update['message'])
                        offset = update['update_id'] + 1
                            
            except KeyboardInterrupt:
                print("\n👋 Бот остановлен")
                break
            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(5)

if __name__ == "__main__":
    # Отключаем предупреждения SSL
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    # Запускаем бота
    bot = TelegramAIBot()
    bot.run()