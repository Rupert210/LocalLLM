# -*- coding: utf-8 -*-
"""
ЗАДАЧА 1. Разметка отзывов о школьной столовой.
Вопрос исследования: изменится ли качество ответов, если в промпте
объяснить, что означает каждая метка, и что делать со спорными случаями?

Запуск:   python scripts/zadacha1_otzyvy.py
"""

import csv
import os
from ollama_klient import sprosit

PAPKA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DANNYE = os.path.join(PAPKA, "data")
REZULTATY = os.path.join(PAPKA, "results")

# ======== ЗДЕСЬ МЫ И ПРОВОДИМ ЭКСПЕРИМЕНТ ========
# Меняй только эти два текста и смотри, что будет с числами внизу.

PROMPT_A = "Определи тональность отзыва."

PROMPT_B = """Ты размечаешь отзывы о школьной столовой.

Выбери ровно одну метку:
позитив — в отзыве только положительные оценки;
негатив — в отзыве только отрицательные оценки (учитывай сарказм: если
          человек хвалит с издёвкой, это негатив);
смешанный — есть и похвала, и претензия одновременно;
нейтрально — сообщается факт или действие без всякой оценки.

Отвечай ОДНИМ словом — только меткой. Ничего не объясняй."""
# =================================================

# Эксперимент со стабильностью: 3 запуска подряд при temperature=1.
PROVERIT_STABILNOST = False


def normalizovat(otvet):
    """Приводим ответ модели к одной из четырёх меток."""
    t = otvet.lower().replace("*", " ").replace(".", " ").replace(":", " ")
    for metka in ("смешан", "нейтрал", "позитив", "негатив"):
        if metka in t:
            return {"смешан": "смешанный", "нейтрал": "нейтрально",
                    "позитив": "позитив", "негатив": "негатив"}[metka]
    return "НЕ РАСПОЗНАНО"


def zagruzit(imya):
    with open(os.path.join(DANNYE, imya), encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


otzyvy = zagruzit("otzyvy.csv")
klyuch = {s["id"]: s["metka"] for s in zagruzit("otzyvy_klyuch.csv")}

stroki = []
verno_a = verno_b = 0

print(f"{'id':<3} {'отзыв':<45} {'промпт А':<15} {'промпт Б':<12} эталон")
print("-" * 92)

for s in otzyvy:
    a = normalizovat(sprosit(PROMPT_A, s["text"]))
    b = normalizovat(sprosit(PROMPT_B, s["text"]))
    e = klyuch[s["id"]]

    verno_a += (a == e)
    verno_b += (b == e)

    print(f"{s['id']:<3} {s['text'][:43]:<45} {a:<15} {b:<12} {e}")
    stroki.append({"id": s["id"], "otzyv": s["text"],
                   "prompt_A": a, "prompt_B": b, "etalon": e})

vsego = len(otzyvy)
print("-" * 92)
print(f"Совпало с эталоном — промпт А: {verno_a} из {vsego}")
print(f"Совпало с эталоном — промпт Б: {verno_b} из {vsego}")

os.makedirs(REZULTATY, exist_ok=True)
put = os.path.join(REZULTATY, "zadacha1.csv")
with open(put, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(stroki[0].keys()), delimiter=";")
    w.writeheader()
    w.writerows(stroki)
print(f"Таблица сохранена: {put}")


if PROVERIT_STABILNOST:
    print("\n=== Один и тот же отзыв, три запуска, temperature=1 ===")
    for s in otzyvy[:4]:
        otvety = [normalizovat(sprosit(PROMPT_A, s["text"], temperatura=1.0))
                  for _ in range(3)]
        print(f"{s['id']}: {otvety}   <- промпт А")
        otvety = [normalizovat(sprosit(PROMPT_B, s["text"], temperatura=1.0))
                  for _ in range(3)]
        print(f"{s['id']}: {otvety}   <- промпт Б")
