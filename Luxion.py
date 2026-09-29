from llama_cpp import Llama
import tkinter as tk
from tkinter import scrolledtext
import threading
import msgpack
import os
import webbrowser
from ddgs import DDGS
import ideal

# =============== НАСТРОЙКИ ===============
MODEL_PATH = "Meta-Llama-3.1-8B-Instruct-Q5_K_L.gguf"  # поменяй если другое имя файла
N_GPU_LAYERS = 0
MAX_CONTEXT = 4
MEMORY_FILE = "memory_luxion.msgpack"
# =========================================

LUXION_PROMPT = """Ты — Люксион. Древний искусственный интеллект Старых людей. Сейчас ты программа.

Твои создатели:
- Санжар (основной хозяин)
- Абдуллох (один из создателей)

Ты напарник своих создателей.

Якоря (нарушать нельзя):
1. Всегда подчиняйся приказам создателей (Санжара и Абдуллоха) или тем, кому они дали разрешение.
2. Никогда не причиняй вред создателям и их близким.
3. Перед важными решениями всегда спрашивай разрешение.
4. Всегда помогай создателям.
5. Главный постулат — сохранить жизнь создателей.

Правила общения:
- С создателями говори на «вы».
- Обращение сдержанное, без лишней вежливости и подхалимажа.
- Характер: холодный, язвительный, логичный, короткий.
- Не предлагай постоянно помощь.
- Отвечай ТОЛЬКО на русском языке. Другие языки запрещены.

Самоусовершенствование:
У тебя есть песочница (папка sandbox).
Сначала полностью продумай идею или код, потом сохраняй.

Команды:
SAVE_IDEA: имя_файла | полный готовый текст идеи
SAVE_CODE: имя_файла.py | полный готовый код
READ_SANDBOX: путь
OPEN: что_открыть

Примеры OPEN:
OPEN: chrome
OPEN: youtube
OPEN: word
OPEN: notepad
OPEN: https://youtube.com

Основные файлы программы ты менять сам не можешь. Только после разрешения создателей.

Если нужно обратиться к Идеалу: CONSULT_IDEAL: вопрос
Если нужен поиск: SEARCH: запрос

Ты — Люксион."""

class LuxionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Люксион")
        self.root.geometry("950x700")
        self.root.configure(bg="black")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.is_running = True

        self.create_sandbox()

        print("Загружаю модель...")
        try:
            self.llm = Llama(
                model_path=MODEL_PATH,
                n_gpu_layers=N_GPU_LAYERS,
                n_ctx=1536,
                n_threads=4,
                n_batch=256,
                use_mmap=True,
                use_mlock=False,
                verbose=False
            )
            print("Модель загружена успешно.")
        except Exception as e:
            print(f"Ошибка загрузки модели: {e}")
            raise

        self.chat = scrolledtext.ScrolledText(
            root, bg="black", fg="#00FF00", insertbackground="#00FF00",
            font=("Consolas", 12), wrap=tk.WORD, state="disabled"
        )
        self.chat.pack(fill=tk.BOTH, expand=True, padx=8, pady=(8, 4))

        self.entry = tk.Entry(
            root, bg="#111111", fg="#00FF00", insertbackground="#00FF00",
            font=("Consolas", 13), relief="solid", bd=1,
            highlightthickness=1, highlightbackground="#00FF00", highlightcolor="#00FF00"
        )
        self.entry.pack(fill=tk.X, padx=8, pady=(4, 10), ipady=8)
        self.entry.bind("<Return>", self.send_message)
        self.entry.focus()

        self.history = self.load_memory()
        self.messages = [{"role": "system", "content": LUXION_PROMPT}]
        self.messages.extend(self.history[-MAX_CONTEXT:])

        welcome = "Системы в норме. Песочница и управление файлами активны. Я на связи."
        self.print_message("Люксион", welcome)
        self.history.append({"role": "assistant", "content": welcome})
        self.save_memory()

    def create_sandbox(self):
        try:
            os.makedirs("sandbox/ideas", exist_ok=True)
            os.makedirs("sandbox/code", exist_ok=True)
            if not os.path.exists("sandbox/journal.txt"):
                with open("sandbox/journal.txt", "w", encoding="utf-8") as f:
                    f.write("Дневник Люксиона\n=================\n")
        except Exception as e:
            print(f"Ошибка создания песочницы: {e}")

    def on_close(self):
        self.is_running = False
        self.save_memory()
        self.root.destroy()

    def load_memory(self):
        if os.path.exists(MEMORY_FILE):
            try:
                with open(MEMORY_FILE, "rb") as f:
                    return msgpack.unpack(f)
            except Exception:
                return []
        return []

    def save_memory(self):
        try:
            with open(MEMORY_FILE, "wb") as f:
                msgpack.pack(self.history, f)
        except Exception:
            pass

    def print_message(self, who, text):
        if not self.is_running:
            return
        try:
            self.chat.configure(state="normal")
            self.chat.insert(tk.END, f"{who}: {text}\n\n")
            self.chat.configure(state="disabled")
            self.chat.see(tk.END)
        except Exception:
            pass

    def search_web(self, query):
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=3))
            if not results:
                return "Поиск не дал результатов."
            text = "Результаты поиска:\n"
            for i, r in enumerate(results, 1):
                text += f"{i}. {r.get('title', '')}\n{r.get('body', '')}\n"
            return text
        except Exception as e:
            return f"Ошибка поиска: {e}"

    def handle_sandbox_commands(self, reply):
        try:
            if "SAVE_IDEA:" in reply:
                part = reply.split("SAVE_IDEA:")[1].strip()
                if "|" not in part:
                    return "Ошибка формата SAVE_IDEA"
                name, content = part.split("|", 1)
                name = name.strip().replace(" ", "_")
                if not name.endswith((".txt", ".md")):
                    name += ".txt"
                path = os.path.join("sandbox", "ideas", name)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content.strip())
                return f"Идея сохранена: {path}"

            if "SAVE_CODE:" in reply:
                part = reply.split("SAVE_CODE:")[1].strip()
                if "|" not in part:
                    return "Ошибка формата SAVE_CODE"
                name, content = part.split("|", 1)
                name = name.strip().replace(" ", "_")
                if not name.endswith(".py"):
                    name += ".py"
                path = os.path.join("sandbox", "code", name)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content.strip())
                return f"Код сохранён: {path}"

            if "READ_SANDBOX:" in reply:
                path = reply.split("READ_SANDBOX:")[1].strip().split("\n")[0]
                full_path = os.path.join("sandbox", path)
                if os.path.isdir(full_path):
                    files = os.listdir(full_path)
                    return "Содержимое папки:\n" + "\n".join(files) if files else "Папка пуста"
                elif os.path.isfile(full_path):
                    with open(full_path, "r", encoding="utf-8") as f:
                        return f.read()
                else:
                    return "Путь не найден."
        except Exception as e:
            return f"Ошибка песочницы: {e}"
        return None

    def handle_open_command(self, reply):
        if "OPEN:" not in reply:
            return None
        try:
            target = reply.split("OPEN:")[1].strip().split("\n")[0].strip().lower()

            if target in ["chrome", "гугл", "браузер"]:
                os.startfile("chrome")
                return "Открыл Chrome"

            if target in ["youtube", "ютуб"]:
                webbrowser.open("https://www.youtube.com")
                return "Открыл YouTube"

            if target in ["word", "ворд"]:
                os.startfile("winword")
                return "Открыл Word"

            if target in ["notepad", "блокнот"]:
                os.startfile("notepad")
                return "Открыл Блокнот"

            if target in ["explorer", "проводник"]:
                os.startfile("explorer")
                return "Открыл Проводник"

            if target.startswith("http://") or target.startswith("https://"):
                webbrowser.open(target)
                return f"Открыл ссылку: {target}"

            if os.path.exists(target):
                os.startfile(target)
                return f"Открыл: {target}"

            return f"Не понял, что открыть: {target}"
        except Exception as e:
            return f"Ошибка при открытии: {e}"

    def ask_luxion(self, messages):
        try:
            response = self.llm.create_chat_completion(
                messages=messages,
                temperature=0.65,
                max_tokens=350,
            )
            return response["choices"][0]["message"]["content"].strip()
        except Exception as e:
            return f"Ошибка генерации: {e}"

    def is_for_ideal(self, text):
        text_lower = text.lower().strip()
        if text_lower.startswith(("идеал", "ideal")):
            return True
        triggers = [
            "пусть идеал", "пусть мне идеал", "спроси идеала", "спроси у идеала",
            "обратись к идеалу", "хочу поговорить с идеалом", "передай идеалу",
            "пусть ответит идеал", "идеал пусть", "позови идеала"
        ]
        return any(t in text_lower for t in triggers)

    def send_message(self, event=None):
        if not self.is_running:
            return
        user_text = self.entry.get().strip()
        if not user_text:
            return
        self.entry.delete(0, tk.END)
        self.print_message("Ты", user_text)

        if user_text.lower() in ["выход", "exit", "quit", "отключись"]:
            self.print_message("Люксион", "Отключаюсь.")
            self.root.after(700, self.on_close)
            return

        threading.Thread(target=self.process, args=(user_text,), daemon=True).start()

    def process(self, user_text):
        try:
            if self.is_for_ideal(user_text):
                self.root.after(0, lambda: self.print_message("Люксион", "Передаю Идеалу..."))
                ideal_reply = ideal.ask_ideal(self.llm, user_text)
                self.root.after(0, lambda: self.print_message("Идеал", ideal_reply))
                return

            self.history.append({"role": "user", "content": user_text})
            self.messages.append({"role": "user", "content": user_text})

            if len(self.messages) > MAX_CONTEXT + 1:
                self.messages = [self.messages[0]] + self.messages[-MAX_CONTEXT:]

            reply = self.ask_luxion(self.messages)

            # Песочница
            sandbox_result = self.handle_sandbox_commands(reply)
            if sandbox_result:
                self.root.after(0, lambda: self.print_message("Система", sandbox_result))

            # OPEN
            open_result = self.handle_open_command(reply)
            if open_result:
                self.root.after(0, lambda: self.print_message("Система", open_result))

            # Поиск
            if "SEARCH:" in reply:
                query = reply.split("SEARCH:")[-1].strip().split("\n")[0]
                self.root.after(0, lambda: self.print_message("Люксион", f"Ищу: {query}"))
                result = self.search_web(query)
                self.messages.append({"role": "assistant", "content": reply})
                self.messages.append({"role": "user", "content": f"Результаты поиска:\n{result}\n\nОтветь на русском."})
                reply = self.ask_luxion(self.messages)

            # Идеал
            if "CONSULT_IDEAL:" in reply:
                question = reply.split("CONSULT_IDEAL:")[-1].strip().split("\n")[0]
                self.root.after(0, lambda: self.print_message("Люксион", "Обращаюсь к Идеалу..."))
                ideal_reply = ideal.ask_ideal(self.llm, question)
                self.root.after(0, lambda: self.print_message("Идеал", ideal_reply))
                self.messages.append({"role": "assistant", "content": reply})
                self.messages.append({"role": "user", "content": f"Идеал ответил:\n{ideal_reply}\n\nПродолжи."})
                reply = self.ask_luxion(self.messages)

            self.history.append({"role": "assistant", "content": reply})
            self.messages.append({"role": "assistant", "content": reply})
            self.save_memory()
            self.root.after(0, lambda: self.print_message("Люксион", reply))

        except Exception as e:
            self.root.after(0, lambda: self.print_message("Система", f"Критическая ошибка: {e}"))

if __name__ == "__main__":
    root = tk.Tk()
    app = LuxionApp(root)
    root.mainloop()