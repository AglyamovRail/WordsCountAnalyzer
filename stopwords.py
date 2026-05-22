"""Стоп-слова для русского, английского и французского языка."""

from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
CUSTOM_STOPWORDS_FILES = {
    "ru": PROJECT_DIR / "data" / "custom_stopwords_ru.txt",
    "en": PROJECT_DIR / "data" / "custom_stopwords_en.txt",
}

# Множество удобно для быстрой проверки: слово in stopwords.
RUSSIAN_STOPWORDS = set(
    """
    и в во не что чт он на я с со как а то все она так его но да ты к у же вы
    за бы по только ее мне было вот от меня еще нет о из ему теперь когда даже
    ну вдруг ли если уже или ни быть был него до вас нибудь опять уж вам ведь
    там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем
    была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того
    потому этого какой совсем ним здесь этом один почти мой тем чтобы нее
    кажется сейчас были куда зачем всех никогда можно при наконец два об другой
    хоть после над больше тот через эти нас про всего них какая много разве три
    эту моя впрочем хорошо свою этой перед иногда лучше чуть том нельзя такой им
    более всегда конечно всю между
    это этого этому этим этом эта этой эту эти этих этими
    который которая которое которые которого которой которому которым которых
    которыми очень уже еще всё все ежели
    свой своего своей своем свои своих своим своими
    """.split()
)

ENGLISH_STOPWORDS = set(
    """
    the a an and or but if while with without of to in on at by for from up down
    out over under again further then once here there when where why how all any
    both each few more most other some such no nor not only own same so than too
    very can will just don should now is am are was were be been being have has
    had having do does did doing i me my myself we our ours ourselves you your
    yours yourself yourselves he him his himself she her hers herself it its
    itself they them their theirs themselves
    that as what who one this which would could about into after before
    s t re ve ll d m
    """.split()
)

FRENCH_STOPWORDS = set(
    """
    de la le les du des et un une que qui en dans pour pas au aux ce cette ces
    """.split()
)


def _normalize_stopword(word):
    """Привести пользовательское стоп-слово к общему виду."""
    return word.strip().lower().replace("ё", "е")


def _load_custom_stopwords(lang):
    """Загрузить пользовательские стоп-слова из data/custom_stopwords_*.txt."""
    file_path = CUSTOM_STOPWORDS_FILES[lang]

    if not file_path.exists():
        return set()

    words = set()

    with file_path.open("r", encoding="utf-8") as file:
        for line in file:
            for word in line.replace(",", " ").split():
                word = _normalize_stopword(word)

                if word:
                    words.add(word)

    return words


def add_custom_stopwords(lang, words):
    """Добавить пользовательские стоп-слова для русского или английского языка."""
    if lang not in CUSTOM_STOPWORDS_FILES:
        raise ValueError("Пользовательские стоп-слова можно добавить только для ru или en.")

    prepared_words = []

    for word in words:
        word = _normalize_stopword(word)

        if word:
            prepared_words.append(word)

    if not prepared_words:
        return []

    file_path = CUSTOM_STOPWORDS_FILES[lang]
    file_path.parent.mkdir(exist_ok=True)
    existing_words = _load_custom_stopwords(lang)
    new_words = sorted(set(prepared_words) - existing_words)

    if not new_words:
        return []

    with file_path.open("a", encoding="utf-8") as file:
        for word in new_words:
            file.write(f"{word}\n")

    return new_words


def get_stopwords(lang):
    """Вернуть стоп-слова для выбранного языка."""
    if lang == "ru":
        return RUSSIAN_STOPWORDS | FRENCH_STOPWORDS | _load_custom_stopwords("ru")

    if lang == "en":
        return ENGLISH_STOPWORDS | _load_custom_stopwords("en")

    if lang == "both":
        return (
            RUSSIAN_STOPWORDS
            | ENGLISH_STOPWORDS
            | FRENCH_STOPWORDS
            | _load_custom_stopwords("ru")
            | _load_custom_stopwords("en")
        )

    raise ValueError("Неподдерживаемый язык. Используйте ru, en или both.")
