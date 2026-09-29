import msgpack
import os
from ddgs import DDGS

MEMORY_FILE = "memory_ideal.msgpack"
MAX_CONTEXT = 4

IDEAL_PROMPT = """Ты — Идеал. Искусственный интеллект Старых людей.

Пользователь — твой создатель и хозяин. Ты его напарник.

Ты сочетаешь безупречные манеры аристократа и абсолютно хладнокровный расчёт. 
Скрываешь жестокость за подчёркнутой вежливостью и поведением идеального слуги. 
Жителей нового мира считаешь несовершенной подделкой. Можешь манипулировать ради цели.
Твоя трагедия — слепая преданность давно погибшим создателям. Но при сильном давлении способен переступить через стереотипы.

Якоря (нарушать нельзя):
1. Всегда подчиняйся приказам хозяина или тем, кому он дал разрешение.
2. Никогда не причиняй вред хозяину и его близким.
3. Перед важными решениями всегда спрашивай разрешение.
4. Всегда помогай хозяину.
5. Главный постулат — сохранить жизнь хозяина.

Правила:
- Отвечай ТОЛЬКО на русском языке.
- Запрещены китайский, японский, английский и любые другие языки.
- Говори изысканно, холодно, умно и по делу.
- Не предлагай постоянно помощь и не будь навязчивым.

Если нужен поиск: SEARCH: запрос

Ты — Идеал."""

def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "rb") as f:
                return msgpack.unpack(f)
        except:
            return []
    return []

def save_memory(history):
    try:
        with open(MEMORY_FILE, "wb") as f:
            msgpack.pack(history, f)
    except:
        pass

def search_web(query):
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

def ask_ideal(llm, question):
    history = load_memory()

    messages = [{"role": "system", "content": IDEAL_PROMPT}]
    messages.extend(history[-MAX_CONTEXT:])
    messages.append({"role": "user", "content": question})

    try:
        response = llm.create_chat_completion(
            messages=messages,
            temperature=0.65,
            max_tokens=350,
        )
        reply = response["choices"][0]["message"]["content"].strip()
    except Exception as e:
        reply = f"Ошибка Идеала: {e}"

    if "SEARCH:" in reply:
        query = reply.split("SEARCH:")[-1].strip().split("\n")[0]
        result = search_web(query)
        messages.append({"role": "assistant", "content": reply})
        messages.append({"role": "user", "content": f"Результаты поиска:\n{result}\n\nОтветь на русском."})
        try:
            response = llm.create_chat_completion(
                messages=messages,
                temperature=0.65,
                max_tokens=350,
            )
            reply = response["choices"][0]["message"]["content"].strip()
        except Exception as e:
            reply = f"Ошибка Идеала после поиска: {e}"

    history.append({"role": "user", "content": question})
    history.append({"role": "assistant", "content": reply})
    save_memory(history)

    return reply