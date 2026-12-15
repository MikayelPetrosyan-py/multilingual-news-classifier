"""Interface and topic labels in English, Russian and Armenian."""

LANGUAGES = {"en": "English", "ru": "Русский", "hy": "Հայերեն"}

TOPICS = [
    ("arts, culture, entertainment and media", "Arts & culture", "Искусство и культура", "Արվեստ և մշակույթ"),
    ("conflict, war and peace", "Conflict & peace", "Конфликты и мир", "Հակամարտություններ և խաղաղություն"),
    ("crime, law and justice", "Law & justice", "Право и правосудие", "Իրավունք և արդարադատություն"),
    ("disaster, accident and emergency incident", "Disasters & accidents", "Бедствия и происшествия", "Աղետներ և պատահարներ"),
    ("economy, business and finance", "Economy & finance", "Экономика и финансы", "Տնտեսություն և ֆինանսներ"),
    ("education", "Education", "Образование", "Կրթություն"),
    ("environment", "Environment", "Окружающая среда", "Շրջակա միջավայր"),
    ("health", "Health", "Здоровье", "Առողջություն"),
    ("human interest", "Human interest", "Человеческие истории", "Մարդկային պատմություններ"),
    ("labour", "Labour", "Труд", "Աշխատանք"),
    ("lifestyle and leisure", "Lifestyle & leisure", "Образ жизни и досуг", "Կենցաղ և ժամանց"),
    ("politics", "Politics", "Политика", "Քաղաքականություն"),
    ("religion", "Religion", "Религия", "Կրոն"),
    ("science and technology", "Science & technology", "Наука и технологии", "Գիտություն և տեխնոլոգիա"),
    ("society", "Society", "Общество", "Հասարակություն"),
    ("sport", "Sport", "Спорт", "Սպորտ"),
    ("weather", "Weather", "Погода", "Եղանակ"),
]

STRINGS = {
    "en": {
        "workspace": "NEWS INTELLIGENCE", "heading": "News classification",
        "intro": "Identify the main topic of a news article in English, Russian or Armenian.",
        "input": "Article input", "output": "Classification result", "title": "Headline",
        "title_hint": "Optional headline", "body": "Article text", "body_hint": "Paste a news article here…",
        "classify": "Classify article", "example": "Try an example", "empty": "Your predicted topic will appear here.",
        "top": "Predicted topic", "scores": "Topic scores", "all": "All 17 topics",
        "note": "Scores are model estimates and may be uncalibrated. Short texts can be less reliable.",
        "theme": "Toggle dark mode", "language": "Interface language", "missing": "Model files are missing. Run the download command in the README.",
        "invalid": "Enter a headline or article text.", "long": "The headline is limited to 256 characters and the article to 20,000.",
        "unavailable": "The model is unavailable. Check the model files and server logs.",
        "footer": "Multilingual news topic classification", "loading": "Classifying…",
    },
    "ru": {
        "workspace": "АНАЛИЗ НОВОСТЕЙ", "heading": "Классификация новостей",
        "intro": "Определите основную тему новости на английском, русском или армянском языке.",
        "input": "Текст статьи", "output": "Результат классификации", "title": "Заголовок",
        "title_hint": "Необязательный заголовок", "body": "Текст новости", "body_hint": "Вставьте текст новости…",
        "classify": "Классифицировать", "example": "Пример", "empty": "Здесь появится предсказанная тема.",
        "top": "Предсказанная тема", "scores": "Оценки тем", "all": "Все 17 тем",
        "note": "Оценки модели могут быть некалиброванными. Короткие тексты менее надёжны.",
        "theme": "Переключить тёмную тему", "language": "Язык интерфейса", "missing": "Файлы модели отсутствуют. Выполните команду загрузки из README.",
        "invalid": "Введите заголовок или текст новости.", "long": "Заголовок ограничен 256 символами, текст — 20 000.",
        "unavailable": "Модель недоступна. Проверьте файлы и журналы сервера.",
        "footer": "Многоязычная классификация новостей", "loading": "Классификация…",
    },
    "hy": {
        "workspace": "ԼՈՒՐԵՐԻ ՎԵՐԼՈՒԾՈՒԹՅՈՒՆ", "heading": "Լուրերի դասակարգում",
        "intro": "Որոշեք անգլերեն, ռուսերեն կամ հայերեն հոդվածի հիմնական թեման։",
        "input": "Հոդվածի տվյալներ", "output": "Դասակարգման արդյունք", "title": "Վերնագիր",
        "title_hint": "Ըստ ցանկության վերնագիր", "body": "Հոդվածի տեքստ", "body_hint": "Տեղադրեք լուրի տեքստը…",
        "classify": "Դասակարգել", "example": "Փորձել օրինակ", "empty": "Կանխատեսված թեման կհայտնվի այստեղ։",
        "top": "Կանխատեսված թեմա", "scores": "Թեմաների գնահատականներ", "all": "Բոլոր 17 թեմաները",
        "note": "Գնահատականները կարող են չլինել կալիբրացված։ Կարճ տեքստերը պակաս հուսալի են։",
        "theme": "Փոխել մուգ տեսքը", "language": "Միջերեսի լեզու", "missing": "Մոդելի ֆայլերը բացակայում են։ Կատարեք README-ի ներբեռնման հրահանգը։",
        "invalid": "Մուտքագրեք վերնագիր կամ հոդվածի տեքստ։", "long": "Վերնագիրը սահմանափակված է 256, տեքստը՝ 20 000 նիշով։",
        "unavailable": "Մոդելն անհասանելի է։ Ստուգեք ֆայլերն ու սերվերի գրանցումները։",
        "footer": "Լուրերի բազմալեզու դասակարգում", "loading": "Դասակարգվում է…",
    },
}


def topic_labels(language: str) -> dict[str, str]:
    column = {"en": 1, "ru": 2, "hy": 3}.get(language, 1)
    return {row[0]: row[column] for row in TOPICS}
