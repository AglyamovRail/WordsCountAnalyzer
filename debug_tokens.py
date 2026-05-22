"""Диагностика подозрительного токена "чт" в текстовом файле."""

import argparse
import re
import sys
import unicodedata
from pathlib import Path

from analyzers import WORD_RE, normalize_text


FRAGMENT_RE = re.compile(r"\S+")

# В Windows-консоли некоторые комбинируемые символы не печатаются напрямую.
# backslashreplace покажет их как \u0301 и не даст скрипту упасть.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="backslashreplace")


def get_context(line, start, end, size=40):
    """Вернуть короткий фрагмент строки вокруг найденного токена."""
    left = max(0, start - size)
    right = min(len(line), end + size)
    return line[left:right].strip()


def print_char_codes(text):
    """Показать каждый символ фрагмента и его Unicode-код."""
    for char in text:
        code = f"U+{ord(char):04X}"
        name = unicodedata.name(char, "UNKNOWN")
        print(f"    {repr(char):>6}  ord={ord(char):<6} {code:<8} {name}")


def has_combining_mark(text):
    """Проверить, есть ли в фрагменте диакритические знаки."""
    normalized = unicodedata.normalize("NFKD", text)
    return any(unicodedata.combining(char) for char in normalized)


def has_latin_letter(text):
    """Проверить, есть ли в фрагменте латинские буквы."""
    for char in text:
        if "LATIN" in unicodedata.name(char, ""):
            return True
    return False


def is_suspicious_fragment(fragment):
    """Понять, стоит ли показать фрагмент в диагностике."""
    lower_fragment = fragment.lower()
    raw_tokens = [token.lower() for token in WORD_RE.findall(fragment)]

    if "чт" in raw_tokens:
        return True

    if "чт" in lower_fragment and has_combining_mark(fragment):
        return True

    if lower_fragment.startswith("чт") and has_latin_letter(fragment):
        return True

    return False


def print_example(line_number, line, fragment_match, example_number):
    """Вывести один пример подозрительного фрагмента."""
    raw_fragment = fragment_match.group()
    normalized_fragment = normalize_text(raw_fragment)

    print(f"\nПример {example_number}. Строка {line_number}")
    print(f"Контекст: {get_context(line, fragment_match.start(), fragment_match.end())}")
    print(f"Фрагмент как в файле: {repr(raw_fragment)}")
    print(f"После normalize_text: {repr(normalized_fragment)}")
    print(f"Токены до нормализации: {WORD_RE.findall(raw_fragment)}")
    print(f"Токены после нормализации: {WORD_RE.findall(normalized_fragment)}")
    print("Символы фрагмента:")
    print_char_codes(raw_fragment)


def print_accent_check():
    """Показать, что слово с ударением превращается в обычное 'что'."""
    word = "что\u0301"
    normalized_word = normalize_text(word)

    print("\nПроверка слова с ударением")
    print(f"Исходное слово: {repr(word)}")
    print(f"После normalize_text: {repr(normalized_word)}")
    print(f"Токены после нормализации: {WORD_RE.findall(normalized_word)}")
    print("Символы исходного слова:")
    print_char_codes(word)


def debug_tokens(file_path, limit):
    """Найти токен 'чт' и вывести несколько примеров."""
    path = Path(file_path)
    total_token_matches = 0
    total_suspicious_fragments = 0
    printed = 0

    try:
        with path.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                line = line.rstrip("\n")

                for match in WORD_RE.finditer(line):
                    if match.group().lower() == "чт":
                        total_token_matches += 1

                for fragment_match in FRAGMENT_RE.finditer(line):
                    if is_suspicious_fragment(fragment_match.group()):
                        total_suspicious_fragments += 1

                        if printed < limit:
                            printed += 1
                            print_example(line_number, line, fragment_match, printed)
    except FileNotFoundError:
        print(f"Ошибка: файл не найден: {file_path}")
        return 1
    except UnicodeDecodeError:
        print(
            "Ошибка: не удалось прочитать файл в кодировке utf-8. "
            "Проверьте кодировку файла."
        )
        return 1
    except OSError as error:
        print(f"Ошибка чтения файла: {error}")
        return 1

    print(f"\nВсего найдено токенов 'чт': {total_token_matches}")
    print(f"Всего подозрительных фрагментов: {total_suspicious_fragments}")

    if total_token_matches == 0:
        print("Подозрительный токен 'чт' не найден.")

    print_accent_check()
    return 0


def build_parser():
    """Создать парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(description="Поиск подозрительного токена 'чт'")
    parser.add_argument("file_path", help="путь к текстовому файлу")
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="сколько примеров вывести",
    )
    return parser


def main():
    """Точка входа для диагностического скрипта."""
    parser = build_parser()
    args = parser.parse_args()

    if args.limit <= 0:
        print("Ошибка: --limit должен быть положительным числом.")
        return 1

    return debug_tokens(args.file_path, args.limit)


if __name__ == "__main__":
    raise SystemExit(main())
