import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path


# Шаблон ищет русские и английские слова.
# Если рядом со словом есть цифра, такой фрагмент не считается словом.
WORD_RE = re.compile(
    r"(?<![0-9A-Za-zА-Яа-яЁё])[A-Za-zА-Яа-яЁё]+(?![0-9A-Za-zА-Яа-яЁё])"
)

LATIN_TO_CYRILLIC = str.maketrans(
    {
        "a": "а",
        "e": "е",
        "o": "о",
        "p": "р",
        "c": "с",
        "x": "х",
        "y": "у",
        "k": "к",
        "m": "м",
        "t": "т",
        "h": "н",
        "b": "в",
    }
)


def has_cyrillic(word):
    return any("а" <= char <= "я" or char == "ё" for char in word)


def has_latin(word):
    return any("a" <= char <= "z" for char in word)


def _matches_text_language(word, text_lang):
    if text_lang == "ru":
        return has_cyrillic(word)

    if text_lang == "en":
        return has_latin(word) and not has_cyrillic(word)

    return True


@lru_cache(maxsize=1)
def _get_morph_analyzer():
    # Анализатор создается небыстро, поэтому держим один экземпляр на весь запуск.
    try:
        import pymorphy3
    except ImportError as error:
        raise RuntimeError(
            "Библиотека pymorphy3 не установлена. Выполните: pip install pymorphy3"
        ) from error

    return pymorphy3.MorphAnalyzer()


def lemmatize_russian_word(word):
    if not has_cyrillic(word):
        return word

    return _get_morph_analyzer().parse(word)[0].normal_form


def normalize_text(text):
    text = text.lower()
    text = text.replace("ё", "е")

    # NFKD раскладывает буквы с ударениями на букву и отдельный знак ударения.
    # Букву "й" сохраняем отдельно, чтобы она не превратилась в "и".
    text = text.replace("й", "\ue000")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.replace("\ue000", "й")

    return text


def fix_mixed_cyrillic_word(word):
    # Если в слове есть русская буква, считаем слово русским.
    # Тогда похожие латинские буквы заменяем на русские.
    if has_cyrillic(word):
        return word.translate(LATIN_TO_CYRILLIC)

    return word


def _raise_read_error(error, file_path):
    if isinstance(error, FileNotFoundError):
        raise FileNotFoundError(f"Файл не найден: {file_path}") from None

    if isinstance(error, UnicodeDecodeError):
        raise UnicodeError(
            "Не удалось прочитать файл в кодировке utf-8. "
            "Проверьте кодировку файла или сохраните его как utf-8."
        ) from None

    raise OSError(f"Ошибка чтения файла: {error}") from None


def _add_words_to_counter(words, stopwords, counter, use_morphology=False, text_lang="both"):
    for word in words:
        word = fix_mixed_cyrillic_word(word)

        # Одиночные буквы часто появляются из-за пунктуации или сокращений.
        if len(word) < 2:
            continue

        if not _matches_text_language(word, text_lang):
            continue

        if word in stopwords:
            continue

        if use_morphology and has_cyrillic(word):
            word = lemmatize_russian_word(word)

            if word in stopwords:
                continue

        counter[word] += 1


def count_words_regex(file_path, stopwords, use_morphology=False, text_lang="both"):
    counter = Counter()
    path = Path(file_path)

    try:
        # Файл читается построчно, поэтому большие тексты не загружаются целиком.
        with path.open("r", encoding="utf-8") as file:
            for line in file:
                line = normalize_text(line)
                words = WORD_RE.findall(line)
                _add_words_to_counter(words, stopwords, counter, use_morphology, text_lang)
    except (FileNotFoundError, UnicodeDecodeError, OSError) as error:
        _raise_read_error(error, file_path)

    return counter


def count_words_nltk(file_path, stopwords, use_morphology=False, text_lang="both"):
    try:
        import nltk
        from nltk.corpus import stopwords as nltk_stopwords
        from nltk.tokenize import word_tokenize
    except ImportError as error:
        raise RuntimeError("Библиотека nltk не установлена. Выполните: pip install nltk") from error

    try:
        # Проверяем ресурсы явно, чтобы сообщение об ошибке было понятным.
        nltk.data.find("tokenizers/punkt")
        nltk_stopwords.words("english")
        nltk_stopwords.words("russian")
    except LookupError as error:
        raise RuntimeError(
            "Ресурсы nltk не скачаны. Выполните:\n"
            "python -m nltk.downloader stopwords\n"
            "python -m nltk.downloader punkt"
        ) from error

    counter = Counter()
    path = Path(file_path)

    try:
        with path.open("r", encoding="utf-8") as file:
            for line in file:
                line = normalize_text(line)
                # preserve_line=True не пытается анализировать весь текст как набор предложений.
                tokens = word_tokenize(line, preserve_line=True)

                # Регулярное выражение дополнительно убирает цифры и пунктуацию.
                words = []
                for token in tokens:
                    words.extend(WORD_RE.findall(token))

                _add_words_to_counter(words, stopwords, counter, use_morphology, text_lang)
    except LookupError as error:
        raise RuntimeError(
            "Ресурсы nltk не скачаны. Выполните:\n"
            "python -m nltk.downloader stopwords\n"
            "python -m nltk.downloader punkt"
        ) from error
    except (FileNotFoundError, UnicodeDecodeError, OSError) as error:
        _raise_read_error(error, file_path)

    return counter


def count_words_spacy(file_path, stopwords, lang, use_morphology=False, text_lang="both"):
    try:
        import spacy
    except ImportError as error:
        raise RuntimeError("Библиотека spaCy не установлена. Выполните: pip install spacy") from error

    # Для учебного проекта используем пустые токенизаторы без больших моделей.
    if text_lang == "ru":
        nlp = spacy.blank("ru")
    elif text_lang == "en":
        nlp = spacy.blank("en")
    else:
        # Для both берем простой многоязычный токенизатор.
        nlp = spacy.blank("xx")

    counter = Counter()
    path = Path(file_path)

    try:
        with path.open("r", encoding="utf-8") as file:
            for line in file:
                line = normalize_text(line)

                # Если строка очень длинная, разрешаем spaCy обработать ее.
                if len(line) > nlp.max_length:
                    nlp.max_length = len(line) + 100

                doc = nlp(line)

                words = []
                for token in doc:
                    # WORD_RE оставляет только русские и английские слова.
                    words.extend(WORD_RE.findall(token.text))

                _add_words_to_counter(words, stopwords, counter, use_morphology, text_lang)
    except (FileNotFoundError, UnicodeDecodeError, OSError) as error:
        _raise_read_error(error, file_path)

    return counter


@lru_cache(maxsize=1)
def _get_spacy_russian_model():
    try:
        import spacy
    except ImportError as error:
        raise RuntimeError("Библиотека spaCy не установлена. Выполните: pip install spacy") from error

    try:
        return spacy.load("ru_core_news_sm", disable=["parser", "ner"])
    except OSError as error:
        raise RuntimeError(
            "Модель spaCy для русского языка не установлена. Выполните:\n"
            "python -m spacy download ru_core_news_sm"
        ) from error


def _add_spacy_lemmas_to_counter(doc, stopwords, counter, text_lang="both"):
    for token in doc:
        words = WORD_RE.findall(token.text)

        for word in words:
            word = fix_mixed_cyrillic_word(word)

            if len(word) < 2:
                continue

            if not _matches_text_language(word, text_lang):
                continue

            if word in stopwords:
                continue

            if has_cyrillic(word):
                lemma = token.lemma_.lower().replace("ё", "е")
                lemma = normalize_text(lemma)
                lemma = fix_mixed_cyrillic_word(lemma)

                if WORD_RE.fullmatch(lemma) and len(lemma) >= 2:
                    word = lemma

            if word not in stopwords:
                counter[word] += 1


def count_words_spacy_morph(file_path, stopwords, text_lang="both"):
    nlp = _get_spacy_russian_model()
    counter = Counter()
    path = Path(file_path)

    try:
        with path.open("r", encoding="utf-8") as file:
            lines = (normalize_text(line) for line in file)

            for doc in nlp.pipe(lines, batch_size=100):
                _add_spacy_lemmas_to_counter(doc, stopwords, counter, text_lang)
    except (FileNotFoundError, UnicodeDecodeError, OSError) as error:
        _raise_read_error(error, file_path)

    return counter
