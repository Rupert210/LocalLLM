# -*- coding: utf-8 -*-
"""
Мини-клиент к локальной Ollama.
Ставить ничего не нужно: используется только стандартная библиотека Python.

Проверить, что всё работает:  python scripts/proverka.py
"""

import json
import re
import urllib.request
import urllib.error

# ---- Настройки, которые можно менять ----
MODEL = "gemma4:12b"  # точное имя тега можно посмотреть командой  ollama list
ADRES = "http://localhost:11434/api/chat"
KONTEKST = 32768  # ВАЖНО: это значение отправляется с КАЖДЫМ запросом и
                  # перекрывает настройку сервера Ollama. Если здесь оставить
                  # маленькое число, настройка сервера работать не будет.
                  # Хватит и 8192; больше — если добавляете свои документы.
TAYMAUT = 600  # секунд; на слабом железе первый запрос бывает долгим
# -----------------------------------------

# Служебные метки, которыми модели отделяют "размышления" от ответа.
# Мы режим размышлений не включаем, но блок всё равно может появиться.
METKI_KONTSA_RAZMYSHLENIY = ("</think>", "<|channel|>final<|message|>")

# Одиночные теги вида <|start|>, <|end|>, <|message|> — убираем их остатки.
SLUZHEBNYY_TEG = re.compile(r"<\|[^|>]*\|>")


def ubrat_sluzhebnoe(text):
    """
    Отрезает служебный блок "размышлений" и остатки служебных тегов,
    возвращая только сам ответ модели.
    """
    for metka in METKI_KONTSA_RAZMYSHLENIY:
        if metka in text:
            text = text.split(metka)[-1]
    return SLUZHEBNYY_TEG.sub("", text).strip()


def sprosit(sistemnyy_prompt, vopros, temperatura=0.0):
    """
    Отправляет запрос модели и возвращает текст ответа.

    sistemnyy_prompt — инструкция "кем быть и что делать" (её мы и изучаем);
    vopros           — собственно данные/вопрос;
    temperatura      — 0 = максимально предсказуемо, 1 = разнообразно.
    """
    telo = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": sistemnyy_prompt},
            {"role": "user", "content": vopros},
        ],
        "stream": False,
        "options": {"temperature": temperatura, "num_ctx": KONTEKST},
    }

    zapros = urllib.request.Request(
        ADRES,
        data=json.dumps(telo, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )

    # --- Шаг 1: получаем ответ сервера ---
    try:
        with urllib.request.urlopen(zapros, timeout=TAYMAUT) as otvet:
            syroy_otvet = otvet.read().decode("utf-8")

    except urllib.error.HTTPError as oshibka:
        # Сервер ответил, но с ошибкой: чаще всего модель не скачана.
        # HTTPError — наследник URLError, поэтому ловим его ПЕРВЫМ,
        # иначе сообщение будет неверным ("Ollama не запущена").
        podrobnosti = oshibka.read().decode("utf-8", errors="replace").strip()
        raise SystemExit(
            f"Ollama вернула ошибку {oshibka.code}.\n"
            f"Текст ошибки: {podrobnosti or '(пусто)'}\n"
            f"Обычно это значит, что модели нет на диске. Проверь список "
            f"командой  ollama list  и при необходимости выполни:\n"
            f"    ollama pull {MODEL}"
        )

    except TimeoutError:
        raise SystemExit(
            f"Ollama не ответила за {TAYMAUT} секунд.\n"
            "Возможно, модель слишком большая для этого компьютера либо "
            "загружается в память в первый раз. Попробуй ещё раз или "
            "увеличь TAYMAUT в начале файла."
        )

    except urllib.error.URLError as oshibka:
        # До сервера вообще не достучались.
        raise SystemExit(
            f"Не получилось связаться с Ollama по адресу {ADRES}\n"
            f"Причина: {oshibka.reason}\n"
            "Проверь, запущена ли Ollama (в терминале:  ollama serve )."
        )

    # --- Шаг 2: разбираем ответ ---
    # Раньше этот код стоял ВНЕ try, и перехват KeyError не срабатывал.
    try:
        dannye = json.loads(syroy_otvet)
        soderzhimoe = dannye["message"]["content"]
    except (json.JSONDecodeError, KeyError, TypeError):
        raise SystemExit(
            "Ollama ответила в неожиданном формате. Начало ответа:\n"
            + syroy_otvet[:500]
        )

    # --- Шаг 3: предупреждаем, если промпт не влез в контекст ---
    # Ollama молча обрезает слишком длинный ввод, и это легко не заметить.
    dlina_promta = dannye.get("prompt_eval_count")
    if isinstance(dlina_promta, int) and dlina_promta >= KONTEKST:
        print(
            f"[внимание] Промпт занял {dlina_promta} токенов при "
            f"num_ctx={KONTEKST}. Часть текста могла быть отброшена — "
            f"увеличь KONTEKST в начале файла."
        )

    return ubrat_sluzhebnoe(soderzhimoe)
