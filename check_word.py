"""Проверка Unicode-кодов символов в слове."""

import unicodedata


word = input("Введите слово для проверки: ")

for char in word:
    print(char, ord(char), unicodedata.name(char))
