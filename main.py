import argparse
import csv
import sys
from pathlib import Path

from analyzers import (
    count_words_nltk,
    count_words_regex,
    count_words_spacy,
    count_words_spacy_morph,
)
from benchmark import run_benchmark
from stopwords import add_custom_stopwords, get_stopwords


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
DEFAULT_FILE_PATH = PROJECT_DIR / "data" / "RussianText.txt"
METHODS = {
    "1": "regex",
    "2": "nltk",
    "3": "spacy",
    "4": "spacy_morph",
}
LANGUAGES = {
    "1": "ru",
    "2": "en",
    "3": "both",
}


def _save_analysis_csv(counter, method):
    results_dir = PROJECT_DIR / "results"
    results_dir.mkdir(exist_ok=True)

    csv_path = results_dir / f"analysis_{method}.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["rank", "word", "count"])

        for rank, (word, count) in enumerate(counter.most_common(), start=1):
            writer.writerow([rank, word, count])

    print(f"\nРезультат сохранен в файл: {csv_path}")


def print_top_words(counter, top_n):
    print(f"{'место':>5} | {'слово':<20} | {'количество':>10}")
    print("-" * 42)

    for place, (word, count) in enumerate(counter.most_common(top_n), start=1):
        print(f"{place:>5} | {word:<20} | {count:>10}")


def analyze_file(file_path, method, top_n, lang, use_morphology=False, text_lang="both"):
    stopwords = get_stopwords(lang)

    if method == "regex":
        counter = count_words_regex(file_path, stopwords, use_morphology, text_lang)
    elif method == "nltk":
        counter = count_words_nltk(file_path, stopwords, use_morphology, text_lang)
    elif method == "spacy":
        counter = count_words_spacy(file_path, stopwords, lang, use_morphology, text_lang)
    elif method == "spacy_morph":
        counter = count_words_spacy_morph(file_path, stopwords, text_lang)
    else:
        raise ValueError("Неподдерживаемый метод.")

    print_top_words(counter, top_n)
    _save_analysis_csv(counter, method)


def _print_menu(settings):
    print("\n=== Анализатор частоты слов ===")
    print(f"Файл: {settings['file_path']}")
    print(f"Язык текста: {settings['text_lang']}")
    print(f"Язык стоп-слов: {settings['lang']}")
    print(f"Количество слов в top: {settings['top_n']}")
    print(f"Морфологический анализ: {'включен' if settings['use_morphology'] else 'выключен'}")
    print("\n1. Протестировать все способы")
    print("2. Выбрать и запустить один способ")
    print("3. Добавить русские стоп-слова")
    print("4. Добавить английские стоп-слова")
    print("5. Изменить файл")
    print("6. Изменить язык текста")
    print("7. Изменить язык стоп-слов")
    print("8. Изменить количество слов в top")
    print("9. Включить/выключить морфологический анализ")
    print("0. Выход")


def _ask_choice(prompt, allowed_values):
    while True:
        choice = input(prompt).strip()

        if choice in allowed_values:
            return choice

        print("Такого пункта нет. Попробуйте еще раз.")


def _ask_yes_no(prompt):
    while True:
        value = input(prompt).strip().lower()

        if value in {"", "y", "yes", "д", "да"}:
            return True

        if value in {"n", "no", "н", "нет", "0"}:
            return False

        print("Введите да или нет.")


def _ask_positive_int(prompt, default_value):
    while True:
        value = input(prompt).strip()

        if not value or value == "0":
            return default_value

        try:
            number = int(value)
        except ValueError:
            print("Введите целое число.")
            continue

        if number > 0:
            return number

        print("Число должно быть больше нуля.")


def _resolve_data_file(file_name):
    file_name = file_name.strip().strip('"')

    if not file_name:
        return None

    path = Path(file_name)

    if path.parent != Path("."):
        return str(path)

    if path.suffix:
        return str(DATA_DIR / path.name)

    return str(DATA_DIR / f"{path.name}.txt")


def _ask_file_path(current_path):
    value = input(
        f"Введите название файла из папки data [{Path(current_path).name}], 0 - назад: "
    ).strip()

    if not value or value == "0":
        return current_path

    return _resolve_data_file(value)


def _ask_language(current_lang):
    print("\n1. ru")
    print("2. en")
    print("3. both")
    print("0. Назад")
    choice = _ask_choice(f"Выберите язык [{current_lang}]: ", {"", "0", *LANGUAGES})

    if not choice or choice == "0":
        return current_lang

    return LANGUAGES[choice]


def _ask_method():
    print("\n1. regex")
    print("2. nltk")
    print("3. spacy")
    print("4. spacy + морфология")
    print("0. Назад")
    choice = _ask_choice("Выберите способ: ", {"0", *METHODS})

    if choice == "0":
        return None

    return METHODS[choice]


def _add_stopwords_interactive(lang):
    title = "русские" if lang == "ru" else "английские"
    value = input(
        f"Введите {title} стоп-слова через пробел или запятую, 0 - назад: "
    ).strip()

    if not value or value == "0":
        print("Добавление стоп-слов отменено.")
        return

    words = value.replace(",", " ").split()
    added_words = add_custom_stopwords(lang, words)

    if added_words:
        print("Добавлены стоп-слова: " + ", ".join(added_words))
    else:
        print("Новых стоп-слов не добавлено.")


def run_interactive_menu():
    settings = {
        "file_path": str(DEFAULT_FILE_PATH),
        "text_lang": "both",
        "lang": "both",
        "top_n": 20,
        "use_morphology": False,
    }

    while True:
        _print_menu(settings)
        choice = _ask_choice("\nВыберите действие: ", set("0123456789"))

        try:
            if choice == "1":
                include_spacy_morph = _ask_yes_no(
                    "Добавить spaCy-морфологию в сравнение? [да/нет]: "
                )

                run_benchmark(
                    settings["file_path"],
                    settings["top_n"],
                    settings["lang"],
                    settings["use_morphology"],
                    settings["text_lang"],
                    include_spacy_morph,
                )
            elif choice == "2":
                method = _ask_method()
                if method is None:
                    continue

                analyze_file(
                    settings["file_path"],
                    method,
                    settings["top_n"],
                    settings["lang"],
                    settings["use_morphology"],
                    settings["text_lang"],
                )
            elif choice == "3":
                _add_stopwords_interactive("ru")
            elif choice == "4":
                _add_stopwords_interactive("en")
            elif choice == "5":
                settings["file_path"] = _ask_file_path(settings["file_path"])
            elif choice == "6":
                settings["text_lang"] = _ask_language(settings["text_lang"])
            elif choice == "7":
                settings["lang"] = _ask_language(settings["lang"])
            elif choice == "8":
                settings["top_n"] = _ask_positive_int(
                    f"Сколько слов выводить [{settings['top_n']}], 0 - назад: ",
                    settings["top_n"],
                )
            elif choice == "9":
                settings["use_morphology"] = not settings["use_morphology"]
            elif choice == "0":
                print("Работа завершена.")
                return 0
        except (FileNotFoundError, UnicodeError, OSError, ValueError, RuntimeError) as error:
            print(f"Ошибка: {error}")


def build_parser():
    parser = argparse.ArgumentParser(description="Анализатор частоты слов в текстовом файле")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser("analyze", help="запустить один метод анализа")
    analyze_parser.add_argument("file_path", help="путь к текстовому файлу")
    analyze_parser.add_argument(
        "--method",
        required=True,
        choices=["regex", "nltk", "spacy", "spacy_morph"],
        help="метод подсчета слов",
    )
    analyze_parser.add_argument("--top", type=int, default=20, help="сколько частых слов вывести")
    analyze_parser.add_argument(
        "--lang",
        default="both",
        choices=["ru", "en", "both"],
        help="язык стоп-слов",
    )
    analyze_parser.add_argument(
        "--text-lang",
        default="both",
        choices=["ru", "en", "both"],
        help="какие слова учитывать по языку текста",
    )
    analyze_parser.add_argument(
        "--morphology",
        action="store_true",
        help="включить морфологический анализ русских слов",
    )

    benchmark_parser = subparsers.add_parser("benchmark", help="сравнить все методы")
    benchmark_parser.add_argument("file_path", help="путь к текстовому файлу")
    benchmark_parser.add_argument("--top", type=int, default=20, help="сколько частых слов вывести")
    benchmark_parser.add_argument(
        "--lang",
        default="both",
        choices=["ru", "en", "both"],
        help="язык стоп-слов",
    )
    benchmark_parser.add_argument(
        "--text-lang",
        default="both",
        choices=["ru", "en", "both"],
        help="какие слова учитывать по языку текста",
    )
    benchmark_parser.add_argument(
        "--morphology",
        action="store_true",
        help="включить морфологический анализ русских слов",
    )

    return parser


def main():
    if len(sys.argv) == 1:
        return run_interactive_menu()

    parser = build_parser()
    args = parser.parse_args()

    if args.top <= 0:
        print("Ошибка: --top должен быть положительным числом.")
        return 1

    try:
        if args.command == "analyze":
            analyze_file(
                args.file_path,
                args.method,
                args.top,
                args.lang,
                args.morphology,
                args.text_lang,
            )
        elif args.command == "benchmark":
            run_benchmark(args.file_path, args.top, args.lang, args.morphology, args.text_lang)
        else:
            parser.print_help()
            return 1
    except (FileNotFoundError, UnicodeError, OSError, ValueError, RuntimeError) as error:
        print(f"Ошибка: {error}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
