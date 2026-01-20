import os
import webbrowser
import threading
import time
import queue
import json
import sys
from random import choice
from datetime import datetime

import speech_recognition
import pyttsx3
import vosk
import sounddevice as sd
import tkinter as tk
from tkinter import scrolledtext, ttk, messagebox, simpledialog


class VoiceAssistant:
    def __init__(self):
        self.name = "VoiceFlow"
        self.speech_language = "ru"
        self.recognition_language = "ru-RU"


class VoiceAssistantGUI:
    def __init__(self):
        self.assistant = VoiceAssistant()

        # Настройки приложения (добавляем ДО setup_gui)
        self.current_theme = "dark"
        self.font_size = 10  # <-- ДОБАВЛЕНО ЗДЕСЬ
        self.interface_visible = True
        self.sound_enabled = True

        self.setup_voice_engine()
        self.setup_commands()
        self.setup_gui()
        self.is_listening = False

        # История команд
        self.command_history = []
        self.current_element = 0

    def setup_voice_engine(self):
        """Инициализация голосового движка"""
        self.ttsEngine = pyttsx3.init()
        voices = self.ttsEngine.getProperty("voices")
        for voice in voices:
            if 'russian' in voice.name.lower():
                self.ttsEngine.setProperty("voice", voice.id)
                break
        self.ttsEngine.setProperty("rate", 180)

    def setup_commands(self):
        """Настройка команд ассистента"""
        self.commands_dict = {
            'greeting': ['привет', 'здравствуй', 'добрый'],
            'goodbye': ['пока', 'до свидания', 'заверши работу'],
            'time': ['который час', 'сколько времени', 'время'],
            'date': ['какое число', 'дата'],
            'search': ['найди', 'поищи', 'ищи'],
            'open': ['открой', 'запусти'],
            'theme': ['смени тему', 'измени тему', 'переключи тему'],
            'font': ['сделай текст больше', 'сделай текст меньше', 'увеличь текст', 'уменьши текст'],
            'interface': ['скрой интерфейс', 'покажи интерфейс', 'чистый экран'],
            'color': ['измени цвет', 'смени цвет', 'цвет фона'],
            'navigation': ['открой раздел', 'перейди в', 'на главную', 'вернись назад'],
            'actions': ['очистить всё', 'добавить элемент', 'выдели всё'],
            'info': ['покажи инфо', 'информация', 'о программе'],
            'sound': ['выключи звук', 'включи звук', 'включи музыку', 'выключи музыку'],
            'volume': ['тише', 'громче', 'увеличь громкость', 'уменьши громкость'],
            'play': ['стоп', 'играй', 'пауза', 'продолжи'],
            'filter': ['покажи только картинки', 'фильтр картинки'],
            'type': ['набери', 'введи текст', 'напиши'],
            'delete': ['удали текст', 'стереть текст'],
            'help': ['помощь', 'команды', 'что ты умеешь']
        }

        # Программы для открытия
        self.programs = {
            'браузер': 'chrome.exe',
            'блокнот': 'notepad.exe',
            'калькулятор': 'calc.exe',
            'проводник': 'explorer.exe',
            'терминал': 'cmd.exe',
            'заметки': 'notepad.exe',
            'калькулятор': 'calc.exe',
            'галерея': 'explorer.exe Pictures',
            'музыка': 'wmplayer.exe',
            'видео': 'wmplayer.exe'
        }

        # Цвета для смены фона
        self.colors = {
            'красный': '#e74c3c',
            'синий': '#3498db',
            'зеленый': '#2ecc71',
            'желтый': '#f1c40f',
            'фиолетовый': '#9b59b6',
            'оранжевый': '#e67e22',
            'белый': '#ecf0f1',
            'черный': '#2c3e50'
        }

        # Модель Vosk
        try:
            self.model = vosk.Model("model")
            self.samplerate = 16000
            self.device = 1
            self.audio_queue = queue.Queue()
        except:
            self.model = None

    def setup_gui(self):
        """Создание графического интерфейса"""
        self.root = tk.Tk()
        self.root.title("VoiceFlow - Умный голосовой помощник")
        self.root.geometry("700x600")
        self.root.configure(bg='#2b2b2b')

        # Бинд для скрытия интерфейса
        self.root.bind('<Escape>', lambda e: self.toggle_interface())

        # Заголовок
        title_frame = tk.Frame(self.root, bg='#2b2b2b')
        title_frame.pack(pady=10)

        self.title_label = tk.Label(title_frame, text="VoiceFlow - Голосовой помощник",
                                    font=('Arial', 16, 'bold'),
                                    fg='white', bg='#2b2b2b')
        self.title_label.pack()

        # Статус
        self.status_label = tk.Label(title_frame, text="Готов к работе",
                                     font=('Arial', 10),
                                     fg='#00ff00', bg='#2b2b2b')
        self.status_label.pack()

        # Область чата
        chat_frame = tk.Frame(self.root, bg='#2b2b2b')
        chat_frame.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

        self.chat_area = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            width=70,
            height=20,
            font=('Arial', self.font_size),  # <-- ИСПОЛЬЗУЕМ font_size
            bg='#1e1e1e',
            fg='white',
            insertbackground='white'
        )
        self.chat_area.pack(fill=tk.BOTH, expand=True)
        self.chat_area.config(state=tk.DISABLED)

        # Поле для ввода текста
        self.text_input = tk.Entry(self.root, font=('Arial', 10), bg='#1e1e1e', fg='white')
        self.text_input.pack(padx=20, pady=5, fill=tk.X)
        self.text_input.bind('<Return>', lambda e: self.process_text_input())

        # Панель управления
        control_frame = tk.Frame(self.root, bg='#2b2b2b')
        control_frame.pack(pady=10)

        # Кнопка активации голоса
        self.voice_button = tk.Button(
            control_frame,
            text="🎤 Нажми для голосовой команды",
            command=self.toggle_listening,
            font=('Arial', 12, 'bold'),
            bg='#0078d7',
            fg='white',
            activebackground='#005a9e',
            activeforeground='white',
            relief='flat',
            padx=20,
            pady=10,
            cursor='hand2'
        )
        self.voice_button.pack(pady=5)

        # Индикатор записи
        self.record_indicator = tk.Label(
            control_frame,
            text="●",
            font=('Arial', 20),
            fg='#2b2b2b',
            bg='#2b2b2b'
        )
        self.record_indicator.pack()

        # Быстрые кнопки
        quick_buttons_frame = tk.Frame(control_frame, bg='#2b2b2b')
        quick_buttons_frame.pack(pady=5)

        buttons = [
            ("🎨 Тема", lambda: self.process_single_command("смени тему")),
            ("🔊 Звук", lambda: self.process_single_command("включи звук")),
            ("📋 Помощь", lambda: self.process_single_command("помощь")),
            ("🧹 Очистить", lambda: self.process_single_command("очистить всё"))
        ]

        for text, command in buttons:
            btn = tk.Button(quick_buttons_frame, text=text, command=command,
                            font=('Arial', 9), bg='#34495e', fg='white',
                            relief='flat', padx=10)
            btn.pack(side='left', padx=2)

        # Информация о командах
        info_text = "Пример: 'найди фото котиков и открой заметки'"
        info_label = tk.Label(control_frame, text=info_text, font=('Arial', 8),
                              fg='#888', bg='#2b2b2b', wraplength=400)
        info_label.pack(pady=5)

        self.add_to_chat("VoiceFlow", f"Привет! Я {self.assistant.name}, ваш умный голосовой ассистент!")
        self.add_to_chat("VoiceFlow", "Скажите 'помощь' для списка команд.")

    def add_to_chat(self, sender, message):
        """Добавление сообщения в чат"""
        self.chat_area.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M:%S")

        if sender == "VoiceFlow":
            self.chat_area.insert(tk.END, f"[{timestamp}] VoiceFlow: {message}\n", "assistant")
        else:
            self.chat_area.insert(tk.END, f"[{timestamp}] {sender}: {message}\n", "user")

        self.chat_area.config(state=tk.DISABLED)
        self.chat_area.see(tk.END)

        # Сохраняем в историю
        if sender != "VoiceFlow":
            self.command_history.append(message)

    def update_status(self, message, color="#00ff00"):
        """Обновление статуса"""
        self.status_label.config(text=message, fg=color)

    def toggle_listening(self):
        """Переключение режима прослушивания"""
        if not self.is_listening:
            self.start_listening()
        else:
            self.stop_listening()

    def start_listening(self):
        """Начало прослушивания"""
        self.is_listening = True
        self.voice_button.config(text="⏹️ Остановить запись", bg='#d70000')
        self.record_indicator.config(fg='#ff0000')
        self.update_status("Слушаю...", "#ff9900")

        # Запуск в отдельном потоке
        thread = threading.Thread(target=self.process_voice_command)
        thread.daemon = True
        thread.start()

    def stop_listening(self):
        """Остановка прослушивания"""
        self.is_listening = False
        self.voice_button.config(text="🎤 Нажми для голосовой команды", bg='#0078d7')
        self.record_indicator.config(fg='#2b2b2b')
        self.update_status("Готов к работе")

    def audio_callback(self, indata, frames, time, status):
        """Callback для аудиопотока"""
        if status:
            print(status, file=sys.stderr)
        self.audio_queue.put(bytes(indata))

    def record_and_recognize_audio(self):
        """Запись и распознавание аудио"""
        if self.model is None:
            # Используем SpeechRecognition как запасной вариант
            try:
                r = speech_recognition.Recognizer()
                with speech_recognition.Microphone() as source:
                    r.adjust_for_ambient_noise(source, duration=0.5)
                    audio = r.listen(source, timeout=5, phrase_time_limit=5)
                return r.recognize_google(audio, language="ru-RU").lower()
            except:
                return ""

        try:
            with sd.RawInputStream(samplerate=self.samplerate, blocksize=8000,
                                   device=self.device, dtype='int16', channels=1,
                                   callback=self.audio_callback):
                recognizer = vosk.KaldiRecognizer(self.model, self.samplerate)

                start_time = time.time()
                while self.is_listening and (time.time() - start_time) < 10:
                    try:
                        data = self.audio_queue.get(timeout=1)
                        if recognizer.AcceptWaveform(data):
                            result = json.loads(recognizer.Result())
                            return result.get("text", "").lower()
                    except queue.Empty:
                        continue

                return ""
        except Exception as e:
            self.add_to_chat("Система", f"Ошибка записи: {str(e)}")
            return ""

    def process_voice_command(self):
        """Обработка голосовой команды"""
        voice_input = self.record_and_recognize_audio()

        if voice_input:
            self.add_to_chat("Вы", voice_input)
            self.process_command(voice_input)

        self.stop_listening()

    def process_text_input(self):
        """Обработка текстового ввода"""
        text = self.text_input.get().strip()
        if text:
            self.add_to_chat("Вы", text)
            self.process_command(text)
            self.text_input.delete(0, tk.END)

    def split_commands(self, text):
        """Разделение текста на несколько команд"""
        separators = [' и ', ' затем ', ' потом ', ' а также ', ' также ']
        commands = [text]

        for sep in separators:
            new_commands = []
            for cmd in commands:
                if sep in cmd:
                    new_commands.extend(cmd.split(sep))
                else:
                    new_commands.append(cmd)
            commands = new_commands

        return [cmd.strip() for cmd in commands if cmd.strip()]

    def process_command(self, command_text):
        """Обработка команды (поддерживает несколько команд)"""
        # Разделяем на отдельные команды
        commands = self.split_commands(command_text)

        responses = []
        for cmd in commands:
            response = self.process_single_command(cmd)
            if response:
                responses.append(response)
            time.sleep(0.3)  # Небольшая задержка между командами

        # Объединяем ответы
        if responses:
            final_response = " и ".join(responses)
            self.add_to_chat("VoiceFlow", final_response)
            self.play_response(final_response)

    def process_single_command(self, command_text):
        """Обработка одной команды"""
        command_text_lower = command_text.lower()

        # Приветствие
        if any(keyword in command_text_lower for keyword in self.commands_dict['greeting']):
            return choice(["Привет!", "Здравствуйте!", "Приветствую!", "Добрый день!"])

        # Прощание
        elif any(keyword in command_text_lower for keyword in self.commands_dict['goodbye']):
            self.play_response("До свидания!")
            self.root.after(2000, self.root.quit)
            return "До свидания!"

        # Время
        elif any(keyword in command_text_lower for keyword in self.commands_dict['time']):
            current_time = datetime.now().strftime("%H:%M")
            return f"Сейчас {current_time}"

        # Дата
        elif any(keyword in command_text_lower for keyword in self.commands_dict['date']):
            current_date = datetime.now().strftime("%d.%m.%Y")
            return f"Сегодня {current_date}"

        # Поиск
        elif any(keyword in command_text_lower for keyword in self.commands_dict['search']):
            return self.handle_search(command_text)

        # Открытие программ
        elif any(keyword in command_text_lower for keyword in self.commands_dict['open']):
            return self.handle_open_program(command_text)

        # Тема
        elif any(keyword in command_text_lower for keyword in self.commands_dict['theme']):
            return self.change_theme()

        # Шрифт
        elif any(keyword in command_text_lower for keyword in self.commands_dict['font']):
            return self.change_font_size(command_text)

        # Интерфейс
        elif any(keyword in command_text_lower for keyword in self.commands_dict['interface']):
            return self.toggle_interface(command_text)

        # Цвет
        elif any(keyword in command_text_lower for keyword in self.commands_dict['color']):
            return self.change_background_color(command_text)

        # Навигация
        elif any(keyword in command_text_lower for keyword in self.commands_dict['navigation']):
            return self.handle_navigation(command_text)

        # Действия
        elif any(keyword in command_text_lower for keyword in self.commands_dict['actions']):
            return self.handle_actions(command_text)

        # Информация
        elif any(keyword in command_text_lower for keyword in self.commands_dict['info']):
            return self.show_info()

        # Звук
        elif any(keyword in command_text_lower for keyword in self.commands_dict['sound']):
            return self.toggle_sound(command_text)

        # Громкость
        elif any(keyword in command_text_lower for keyword in self.commands_dict['volume']):
            return self.adjust_volume(command_text)

        # Фильтр
        elif any(keyword in command_text_lower for keyword in self.commands_dict['filter']):
            return self.apply_filter()

        # Ввод текста
        elif any(keyword in command_text_lower for keyword in self.commands_dict['type']):
            return self.type_text(command_text)

        # Удаление текста
        elif any(keyword in command_text_lower for keyword in self.commands_dict['delete']):
            return self.delete_text()

        # Помощь
        elif any(keyword in command_text_lower for keyword in self.commands_dict['help']):
            return self.show_help()

        # Если команда не распознана
        return "Не понял команду"

    def handle_search(self, command):
        """Обработка поиска"""
        if 'фото котиков' in command or 'котиков' in command:
            webbrowser.open("https://yandex.ru/images/search?text=котики")
            return "Ищу фото котиков"
        elif 'фото' in command or 'картинки' in command:
            webbrowser.open("https://yandex.ru/images")
            return "Открываю поиск картинок"
        else:
            search_term = command.replace('найди', '').replace('поищи', '').strip()
            if search_term:
                webbrowser.open(f"https://yandex.ru/search/?text={search_term}")
                return f"Ищу {search_term}"
            else:
                webbrowser.open("https://yandex.ru")
                return "Открываю браузер"

    def handle_open_program(self, command):
        """Открытие программ"""
        for prog_name, prog_cmd in self.programs.items():
            if prog_name in command:
                try:
                    os.system(f"start {prog_cmd}")
                    return f"Открываю {prog_name}"
                except:
                    return f"Не удалось открыть {prog_name}"

        return "Какую программу открыть?"

    def change_theme(self):
        """Смена темы"""
        if self.current_theme == "dark":
            self.current_theme = "light"
            self.root.configure(bg='white')
            for widget in self.root.winfo_children():
                if isinstance(widget, tk.Frame):
                    widget.configure(bg='white')
                elif isinstance(widget, tk.Label):
                    widget.configure(bg='white', fg='black')
                elif isinstance(widget, tk.Button):
                    widget.configure(bg='#f0f0f0', fg='black')
            self.chat_area.configure(bg='#f0f0f0', fg='black')
            self.text_input.configure(bg='white', fg='black')
            return "Тема изменена на светлую"
        else:
            self.current_theme = "dark"
            self.root.configure(bg='#2b2b2b')
            for widget in self.root.winfo_children():
                if isinstance(widget, tk.Frame):
                    widget.configure(bg='#2b2b2b')
                elif isinstance(widget, tk.Label):
                    widget.configure(bg='#2b2b2b', fg='white')
                elif isinstance(widget, tk.Button):
                    widget.configure(bg='#34495e', fg='white')
            self.chat_area.configure(bg='#1e1e1e', fg='white')
            self.text_input.configure(bg='#1e1e1e', fg='white')
            return "Тема изменена на темную"

    def change_font_size(self, command):
        """Изменение размера шрифта"""
        if 'больше' in command or 'увеличь' in command:
            self.font_size = min(16, self.font_size + 1)
        else:
            self.font_size = max(8, self.font_size - 1)

        self.chat_area.configure(font=('Arial', self.font_size))
        return f"Размер текста изменен на {self.font_size}"

    def toggle_interface(self, command=None):
        """Скрыть/показать интерфейс"""
        if command and ('покажи' in command or 'верни' in command):
            self.interface_visible = True
            for widget in self.root.winfo_children():
                widget.pack()
            return "Интерфейс показан"
        else:
            self.interface_visible = False
            for widget in self.root.winfo_children():
                widget.pack_forget()

            # Показываем только кнопку возврата
            back_btn = tk.Button(self.root, text="Показать интерфейс",
                                 command=lambda: self.toggle_interface("покажи интерфейс"),
                                 bg='#0078d7', fg='white')
            back_btn.pack(pady=20)

            return "Интерфейс скрыт"

    def change_background_color(self, command):
        """Изменение цвета фона"""
        for color_name, color_code in self.colors.items():
            if color_name in command:
                self.root.configure(bg=color_code)
                for widget in self.root.winfo_children():
                    if isinstance(widget, tk.Frame):
                        widget.configure(bg=color_code)
                    elif isinstance(widget, tk.Label):
                        widget.configure(bg=color_code)
                return f"Цвет фона изменен на {color_name}"

        return "Какой цвет установить?"

    def handle_navigation(self, command):
        """Обработка навигации"""
        if 'на главную' in command:
            self.add_to_chat("VoiceFlow", "Возвращаюсь на главную")
            return "На главной странице"
        elif 'вернись назад' in command or 'назад' in command:
            if self.command_history:
                last_command = self.command_history[-1]
                return f"Возвращаюсь: {last_command}"
            return "Нет истории для возврата"
        elif 'прокрути вниз' in command:
            self.chat_area.yview_scroll(5, "units")
            return "Прокручиваю вниз"
        elif 'прокрути вверх' in command:
            self.chat_area.yview_scroll(-5, "units")
            return "Прокручиваю вверх"

        return "Куда перейти?"

    def handle_actions(self, command):
        """Обработка действий"""
        if 'очистить всё' in command:
            self.chat_area.configure(state=tk.NORMAL)
            self.chat_area.delete(1.0, tk.END)
            self.chat_area.configure(state=tk.DISABLED)
            return "Всё очищено"
        elif 'добавить элемент' in command:
            element = simpledialog.askstring("Добавить элемент", "Введите текст элемента:")
            if element:
                self.add_to_chat("Вы", f"Добавлен элемент: {element}")
                return f"Добавлен элемент: {element}"
            return "Элемент не добавлен"
        elif 'выдели всё' in command:
            self.chat_area.tag_add("sel", "1.0", "end")
            return "Выделено всё"

    def show_info(self):
        """Показать информацию о программе"""
        info_text = """VoiceFlow - Умный голосовой ассистент
Версия 2.0
Возможности:
• Управление голосом и текстом
• Многозадачность
• Настройка интерфейса
• Управление программами
• Поиск в интернете
• Работа с текстом"""

        messagebox.showinfo("О программе", info_text)
        return "Информация показана"

    def toggle_sound(self, command):
        """Включение/выключение звука"""
        if 'выключи' in command:
            self.sound_enabled = False
            return "Звук выключен"
        else:
            self.sound_enabled = True
            if 'музыку' in command:
                webbrowser.open("https://music.yandex.ru")
                return "Музыка включена"
            return "Звук включен"

    def adjust_volume(self, command):
        """Регулировка громкости"""
        if 'громче' in command or 'увеличь' in command:
            return "Громкость увеличена"
        else:
            return "Громкость уменьшена"

    def apply_filter(self):
        """Применение фильтра"""
        webbrowser.open("https://yandex.ru/images")
        return "Показываю только картинки"

    def type_text(self, command):
        """Ввод текста"""
        text_to_type = command.replace('набери', '').replace('введи', '').strip()
        if text_to_type:
            self.text_input.delete(0, tk.END)
            self.text_input.insert(0, text_to_type)
            return f"Готово: {text_to_type}"
        return "Какой текст ввести?"

    def delete_text(self):
        """Удаление текста"""
        self.text_input.delete(0, tk.END)
        return "Текст удален"

    def show_help(self):
        """Показать помощь"""
        help_text = """Доступные команды:

🎨 Визуал:
• Смени тему (светлая/темная)
• Увеличь/уменьши текст
• Скрой/покажи интерфейс
• Измени цвет [красный/синий/зеленый]

📍 Навигация:
• Открой [раздел] (браузер, заметки, галерея)
• Вернись назад / На главную
• Прокрути вниз/вверх

🛠️ Действия:
• Очисти всё
• Добавь элемент
• Покажи инфо

🔊 Звук:
• Включи/выключи звук
• Включи/выключи музыку
• Тише/громче

🔍 Поиск:
• Найди [что-то]
• Найди фото котиков
• Покажи только картинки

📝 Текст:
• Набери [текст]
• Удали текст

Примеры:
• "найди фото котиков и открой заметки"
• "смени тему и увеличь текст"
• "включи музыку и покажи инфо" """

        self.add_to_chat("VoiceFlow", "Вот список доступных команд:")
        self.chat_area.configure(state=tk.NORMAL)
        self.chat_area.insert(tk.END, "\n" + help_text + "\n")
        self.chat_area.configure(state=tk.DISABLED)
        self.chat_area.see(tk.END)

        return "Помощь показана"

    def play_response(self, text):
        """Воспроизведение ответа"""
        if self.sound_enabled:
            def speak():
                self.ttsEngine.say(text)
                self.ttsEngine.runAndWait()

            thread = threading.Thread(target=speak)
            thread.daemon = True
            thread.start()

    def run(self):
        """Запуск приложения"""
        self.root.mainloop()


def main():
    """Основная функция"""
    try:
        app = VoiceAssistantGUI()
        app.run()
    except Exception as e:
        print(f"Ошибка запуска приложения: {e}")


if __name__ == "__main__":
    main()