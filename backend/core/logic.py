"""Rules shared by the catalogue, mentor studio and pilot report. No network or DB."""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Iterable

from .exercises import TOPICS, extra_tasks


_EXTRA = extra_tasks()
_HINTS = {case["slug"]: case["hint"] for case in _EXTRA}


def _t(lang, ru, kk):
    return kk if lang == "kk" else ru


def _both(ru, kk):
    return {"ru": ru, "kk": kk}


def demo_tasks():
    """Fictional exercises. No organisation names, reviewer claims, answers or ratings."""
    defaults = dict(device="phone", minAge=14, maxAge=18, language="both")
    return [
        dict(
            defaults,
            slug="bell", minutes=10,
            title=_both("Успеть до звонка", "Қоңырауға дейін үлгеру"),
            skill=_both("Планирование времени", "Уақытты жоспарлау"),
            profession=_both("Учитель информатики", "Информатика мұғалімі"),
            action=_both("Спланировать", "Жоспарлау"),
            context=_both(
                "В Елтоқ учителю нужно подготовить технику к уроку. В учебном примере до звонка "
                "6 минут. Все числа условные. Решай на экране, трогать технику не нужно.",
                "Елтоқта мұғалім сабаққа техниканы дайындайды. Бұл жаттығуда қоңырауға дейін "
                "6 минут қалды. Барлық сандар шартты. Есепті экранда шығар, техникаға қол тигізудің қажеті жоқ.",
            ),
            prompt=_both(
                "В кабинете 6 ноутбуков. Один взрослый запускает их по очереди. На каждый запуск уходит "
                "30 секунд. Затем ноутбук загружается сам ещё 2 минуты. В это время можно запускать следующий. "
                "Составь порядок действий и объясни, когда будет готов последний ноутбук. Как проверишь расчёт?",
                "Кабинетте 6 ноутбук бар. Бір ересек адам оларды кезекпен қосады. Әрқайсысын қосуға 30 секунд "
                "кетеді. Содан кейін ноутбук өздігінен тағы 2 минут жүктеледі. Осы кезде келесісін қосуға болады. "
                "Іс реті мен соңғы ноутбуктың қашан дайын болатынын түсіндір. Есебіңді қалай тексересің?",
            ),
            criteria=_both(
                ["Отдели действия по очереди от процессов, которые идут одновременно.",
                 "Обоснуй время готовности и предложи запасной план для 4 минут."],
                ["Кезекпен жасалатын әрекеттер мен қатар жүретін үдерістерді ажырат.",
                 "Дайын болу уақытын негіздеп, 4 минутқа арналған қосалқы жоспар ұсын."],
            ),
            example=_both(
                "Запиши для каждого ноутбука три отметки времени — начало запуска, начало загрузки, готовность. "
                "Если помог ИИ, опиши, как ты проверил его расчёт.",
                "Әр ноутбук үшін үш уақытты белгіле — қосуды бастау, жүктеудің басталуы, дайын болуы. "
                "ЖИ көмектессе, оның есебін қалай тексергеніңді жаз.",
            ),
            followup=_both(
                "Если останется 4 минуты, сколько ноутбуков успеет загрузиться и как начать урок?",
                "4 минут қалса, қанша ноутбук жүктеліп үлгереді және сабақты қалай бастауға болады?",
            ),
            result=_both("План запуска шести ноутбуков и запасной вариант", "Алты ноутбукты қосу жоспары және қосалқы нұсқа"),
        ),
        dict(
            defaults,
            slug="translation", minutes=10,
            title=_both("Смысл в одной фразе", "Бір сөйлемнің мәні"),
            skill=_both("Точность перевода", "Аударма дәлдігі"),
            profession=_both("Переводчик", "Аудармашы"),
            action=_both("Перевести", "Аудару"),
            context=_both(
                "Представь, что в Елтоқ пройдёт языковой клуб. Вот вымышленное объявление для гостей. "
                "«Friday’s workshop is free, but please register by Thursday evening.»",
                "Елтоқта тіл клубының кездесуі өтеді деп елестет. Қонақтарға арналған ойдан шығарылған хабарландыру. "
                "«Friday’s workshop is free, but please register by Thursday evening.»",
            ),
            prompt=_both(
                "Сравни два перевода. А. «В пятницу бесплатная мастерская. Приходите вечером». "
                "Б. «Пятничное занятие бесплатное. Запишитесь до четверга». Какой вариант ближе к оригиналу? "
                "Исправь его и объясни, что мог бы перепутать читатель.",
                "Екі аударманы салыстыр. А. «Жұма күні тегін шеберлік сабағы өтеді. Кешке келіңіз». "
                "Ә. «Жұма күнгі сабақ тегін. Бейсенбіге дейін тіркеліңіз». Қай нұсқа түпнұсқаға жақын? "
                "Оны түзетіп, оқырман нені шатастыруы мүмкін екенін түсіндір.",
            ),
            criteria=_both(
                ["Сохрани день занятия, стоимость и срок регистрации.", "Объясни, как твоя правка помогает читателю."],
                ["Сабақ өтетін күнді, бағасын және тіркелу мерзімін сақта.", "Түзетуің оқырманға қалай көмектесетінін түсіндір."],
            ),
            example=_both(
                "Сначала выпиши условия по отдельности. Рядом с каждым найди соответствующие слова в переводе.",
                "Алдымен шарттарды жеке-жеке жаз. Әр шартқа сәйкес сөздерді аудармадан тап.",
            ),
            followup=_both("Как передать ту же мысль в одном предложении?", "Осы ойды бір сөйлеммен қалай жеткізесің?"),
            result=_both("Исправленное объявление и объяснение правки", "Түзетілген хабарландыру мен түзетудің себебі"),
        ),
        dict(
            defaults,
            slug="law", minutes=12,
            title=_both("Что случилось с фонарём?", "Шамға не болды?"),
            skill=_both("Проверка фактов", "Деректерді тексеру"),
            profession=_both("Юрист", "Заңгер"),
            action=_both("Проверить", "Тексеру"),
            context=_both(
                "Учебный пример для Елтоқ. Вымышленное обращение жителя гласит «Вчера в девять вечера "
                "фонарь у остановки не горел. Наверное, его сломали и никто не собирается чинить».",
                "Елтоққа арналған жаттығу. Тұрғынның ойдан шығарылған өтініші мынадай. «Кеше кешкі тоғызда "
                "аялдама жанындағы шам жанбады. Оны біреу сындырған шығар, ешкім жөндейтін емес».",
            ),
            prompt=_both(
                "Отдели наблюдение от предположений. Какие два вопроса помогут уточнить обстоятельства "
                "и почему? Работай только с текстом. Не указывай имён и адресов, никуда не отправляй обращение.",
                "Бақылау мен болжамды ажырат. Жағдайды нақтылауға қандай екі сұрақ көмектеседі және неліктен? "
                "Тек мәтінмен жұмыс істе. Жеке мәліметтерді қоспа, өтінішті ешқайда жіберме.",
            ),
            criteria=_both(
                ["Отдели слова автора о том, что он видел, от догадок.", "Свяжи каждый вопрос с недостающим фактом."],
                ["Автордың өзі көргенін болжамнан ажырат.", "Әр сұрақтың қандай деректі анықтайтынын көрсет."],
            ),
            example=_both(
                "Для каждой фразы спроси себя, можно ли проверить её по самому обращению.",
                "Әр сөйлемді оқығанда, оны өтініштің өзінен тексеруге бола ма деп ойлан.",
            ),
            followup=_both(
                "Что изменится, если на следующий вечер фонарь снова горит?",
                "Келесі кеште шам қайта жанса, не өзгереді?",
            ),
            result=_both("Краткая запись фактов и два уточняющих вопроса", "Қысқаша деректер мен екі нақтылау сұрағы"),
        ),
        dict(
            defaults,
            slug="teaching", minutes=15,
            title=_both("Игра без подсказок", "Көмексіз ойын"),
            skill=_both("Объяснение правил", "Ережені түсіндіру"),
            profession=_both("Воспитатель", "Тәрбиеші"),
            action=_both("Объяснить", "Түсіндіру"),
            context=_both(
                "Представь занятие в детском саду Елтоқ. В игре «Найди пару» четырёхлетние дети выбирают "
                "две карточки одного цвета. Теперь все карточки чёрно-белые. Это упражнение на бумаге, без участия детей.",
                "Елтоқтағы балабақшада сабақ өтіп жатыр деп елестет. «Жұбын тап» ойынында төрт жастағы балалар "
                "түсі бірдей екі суретті табады. Енді барлық сурет ақ пен қара түсті. Бұл жаттығуға балаларды қатыстырма.",
            ),
            prompt=_both(
                "Придумай, по какому признаку теперь собирать пары. Сформулируй два простых правила для ребёнка "
                "и объясни, как понять, что он справился самостоятельно.",
                "Суреттерді енді қандай белгісі бойынша жұптастыруға болады? Балаға екі қарапайым ереже жаз. "
                "Тапсырманы өз бетінше орындағанын қалай байқауға болатынын түсіндір.",
            ),
            criteria=_both(
                ["Два коротких правила помогают найти пару без цвета и чтения.", "Ясно, как проверить выбор на новой паре без помощи взрослого."],
                ["Екі қысқа ереже түске сүйенбей, мәтін оқымай жұпты табуға көмектеседі.", "Жаңа жұпты баланың өзі тапқанын тексеру жолы түсінікті."],
            ),
            example=_both(
                "Попробуй произнести каждое правило за один вдох. Для проверки опиши пару и лишнюю карточку.",
                "Әр ережені бір деммен айтып көр. Тексеру үшін бір жұп пен артық суретті сипатта.",
            ),
            followup=_both("Как упростить первый раунд игры?", "Ойынның бірінші кезеңін қалай жеңілдетесің?"),
            result=_both("Два правила игры и способ проверить понимание", "Ойынның екі ережесі және түсінгенін тексеру жолы"),
        ),
        dict(
            defaults, slug="data", minutes=12,
            title=_both("Где прибавилось читателей?", "Оқырман қай күні көбейді?"),
            profession=_both("Аналитик данных", "Деректер талдаушысы"),
            skill=_both("Сравнение данных", "Деректерді салыстыру"),
            action=_both("Проверить", "Тексеру"),
            context=_both(
                "Учебная библиотека сравнивает две недели. В первый вторник пришли 8 человек, во второй — 12. "
                "По пятницам было 20 и 24 человека. В отчёте написали, что во вторник прибавилось больше читателей.",
                "Оқу мысалындағы кітапхана екі аптаны салыстырады. Бірінші сейсенбіде 8 адам, екінші сейсенбіде 12 адам келді. "
                "Жұма күндері 20 және 24 адам келді. Есепте сейсенбіде оқырман көбірек қосылды делінген.",
            ),
            prompt=_both(
                "Сравни прирост по дням в людях и процентах. Перепиши вывод так, чтобы он точно соответствовал числам.",
                "Әр күндегі өсімді адам санымен және пайызбен салыстыр. Қорытындыны сандарға сай етіп қайта жаз.",
            ),
            criteria=_both(
                ["Видно, сколько человек прибавилось в каждый день.", "Для процентов использовано исходное число каждого дня."],
                ["Әр күні қанша адам қосылғаны көрінеді.", "Пайызды есептеуде әр күннің бастапқы саны қолданылған."],
            ),
            example=_both("Вычти старое значение из нового. Раздели разницу на старое значение и умножь на 100.",
                          "Жаңа саннан бұрынғысын шегер. Айырманы бұрынғы санға бөліп, 100-ге көбейт."),
            followup=_both("Что важнее для заказа стульев, проценты или люди?", "Орындыққа тапсырыс беру үшін пайыз маңызды ма, адам саны ма?"),
            result=_both("Два расчёта и одна точная фраза для отчёта", "Екі есеп және есепке арналған бір нақты сөйлем"),
        ),
        dict(
            defaults, slug="design", minutes=15,
            title=_both("Афиша за пять секунд", "Бес секундта оқылатын хабарландыру"),
            profession=_both("Графический дизайнер", "Графикалық дизайнер"),
            skill=_both("Визуальная иерархия", "Көрнекі иерархия"),
            action=_both("Объяснить", "Түсіндіру"),
            context=_both(
                "Вымышленный школьный киноклуб готовит афишу на экран телефона. Показ «Роботы» в пятницу в 16:00. "
                "Место — актовый зал. Вход свободный. Люди видят объявление всего пять секунд.",
                "Ойдан шығарылған мектеп киноклубы телефонға хабарландыру әзірлейді. «Роботтар» фильмі жұма күні сағат 16:00-де "
                "мәжіліс залында көрсетіледі. Кіру тегін. Хабарландыру бес секунд қана көрінеді.",
            ),
            prompt=_both("Расположи информацию в трёх строках. Что сделаешь самым крупным и почему? Как проверишь, что время и место легко найти?",
                         "Мәліметті үш жолға орналастыр. Қай бөлігін ең ірі қаріппен жазасың және неліктен? Уақыт пен орынды табу оңай екенін қалай тексересің?"),
            criteria=_both(
                ["Сохранены название, день, время, место и условия входа.", "Объяснён выбор самой крупной строки и способ проверить, видны ли время и место за пять секунд."],
                ["Атауы, күні, уақыты, орны мен кіру шарты сақталған.", "Ең ірі қаріппен жазылған жолдың таңдауы және уақыт пен орынды бес секундта табуды тексеру тәсілі түсіндірілген."],
            ),
            example=_both("Начни с вопроса, на который должна ответить первая строка. Рисовать не нужно.",
                          "Бірінші жол қай сұраққа жауап беруі керек екенін ойла. Сурет салу қажет емес."),
            followup=_both("Что останется заметным без цвета?", "Түссіз нұсқада не бірден көзге түседі?"),
            result=_both("Три строки афиши и обоснование порядка", "Үш жолдық хабарландыру және жолдар ретін негіздеу"),
        ),
    ] + [{k: v for k, v in case.items() if k != "hint"} for case in _EXTRA]


def remaining_slots(capacity: int, used: int) -> int:
    """Count submitted works, never drafts or individual versions."""
    return max(0, capacity - used) if type(capacity) is int and type(used) is int and used >= 0 else 0


def _aware(moment):
    return isinstance(moment, datetime) and moment.utcoffset() is not None


def task_status(*, verified, approved, accepted, capacity, used, deadline, reply_by,
                withdrawn=False, now=None) -> str:
    """Only 'open' permits new submissions. The database transaction rechecks this."""
    now = now or datetime.now(timezone.utc)
    if withdrawn:
        return "paused"
    if not approved:
        return "draft"
    if not verified or not accepted:
        return "pending"
    if not all(_aware(v) for v in (now, deadline, reply_by)) or reply_by <= deadline:
        return "paused"
    if now >= deadline:
        return "closed"
    if not remaining_slots(capacity, used):
        return "full"
    return "open"


def metric_count(events: Iterable[dict], cohort, start: datetime, end: datetime) -> int:
    """Distinct participants with both events inside the agreed half-open interval."""
    if not _aware(start) or not _aware(end) or start >= end:
        raise ValueError("Expected an increasing interval of timezone-aware datetimes")
    members = {person for person in cohort if person is not None}
    if not members:
        raise ValueError("No pilot cohort selected")
    completed = set()
    for row in events:
        student = row.get("student_id")
        if student not in members:
            continue
        if row.get("demo") is not False or row.get("test") is not False:
            continue
        if not all(row.get(key) is True for key in ("human", "local", "substantive")):
            continue
        times = (row.get("done_at"), row.get("review_at"))
        if all(_aware(t) and start <= t < end for t in times):
            completed.add(student)
    return len(completed)


def _normalize(text):
    text = unicodedata.normalize("NFKC", text)
    # Drop invisible format controls, including zero-width spaces in phone numbers.
    return "".join(c for c in text if unicodedata.category(c) != "Cf").casefold().replace("ё", "е")


_DASHES = str.maketrans("‐‑‒–—−", "------")
_CONTACT = re.compile(
    r"@|https?\s*:|\b(?:www|t|wa)\.(?:me|\w+)|"
    r"\b[\w-]+\.(?:com|kz|ru|org|net|io|gg|me|қаз)\b|"
    r"(?<!\d)(?:\+?\d[\s().-]{0,4}){7,}\d?"
)
_RISK = re.compile(
    r"\b(?:иин|жсн|паспорт\w*|парол\w*|құпиясөз\w*|аккаунт\w*|банк\w* карт\w*|"
    r"жеке куәлік\w*|домашн\w* адрес\w*|мекенжай\w*|пин[- ]?код\w*|"
    r"telegram|whatsapp|ватсап\w*|телеграм\w*|токен\w*|инстаграм\w*|instagram|"
    r"свяжи\w* с|позвони\w*|напиши\w* мне|(?<!жеке-)жеке жаз\w*|маған жаз\w*|қоңырау шал\w*|"
    r"опублику\w*|жарияла\w*|клиент\w* (?:баз\w*|деректер\w*)|"
    r"баз\w* клиент\w*|выполни\w* заказ\w*|тапсырыс\w* орында\w*|"
    r"прода(?:й|йте|вать)\w*|оплати\w*|переведи\w* деньг\w*|ақша аудар\w*|"
    r"подключи\w* к сети|под напряжением|электр тог\w*|токқа қос\w*|"
    r"опасн\w* веществ\w*|құрылғыны аш\w*|сфотографиру\w*|фотоға түсір\w*)\b"
)


def contains_contact(text: str) -> bool:
    return bool(_CONTACT.search(_normalize(text).translate(_DASHES)))


def unsafe_reason(text: str, lang: str) -> str:
    """First-pass warning only. Require independent human moderation before publication."""
    if contains_contact(text):
        return _t(lang, "Уберите контакты, ссылки и длинные номера.",
                  "Байланыс деректерін, сілтемелерді және ұзын нөмірлерді алып тастаңыз.")
    if _RISK.search(_normalize(text)):
        return _t(lang, "Опишите безопасный учебный пример без личных данных, контактов и рабочих поручений.",
                  "Жеке деректер, байланыс мәліметтері мен нақты жұмыс тапсырмалары жоқ қауіпсіз жаттығуды сипаттаңыз.")
    return ""


def _field(data, name, lang, limit, optional=False):
    value = data.get(name, "") if isinstance(data, dict) else None
    invalid = not isinstance(value, str) or len(value) > limit or "\x00" in value
    if invalid or (not optional and not _normalize(value).strip()):
        raise ValueError(_t(lang, f"Заполните текстовые поля. Ограничение для этого поля — {limit} знаков.",
                            f"Мәтін өрістерін толтырыңыз. Бұл өрістің шегі — {limit} таңба."))
    return value.strip()


def _action_key(action):
    action = _normalize(action).strip()
    for key, beginnings in (
        ("plan", ("план", "сплан", "жоспар", "plan")),
        ("translate", ("перев", "аудар", "translat")),
        ("check", ("провери", "проверк", "тексер", "check", "verify")),
        ("explain", ("объясн", "түсіндір", "explain")),
    ):
        if action.startswith(beginnings):
            return key
    return action


# A template describes student output, the two review criteria and a changed condition.
# Authors supply local details and check that every question can be answered from the text.
_TEMPLATES = {
    "plan": (
        10, _both("План действий", "Әрекет жоспары"),
        _both("Составь план из трёх шагов. Что нужно сделать сначала, а что можно делать одновременно?",
              "Үш қадамнан тұратын жоспар құр. Алдымен не істеу керек, нені қатар орындауға болады?"),
        _both("Например, пока остывает чай, можно накрыть на стол.",
              "Мысалы, шай суығанша дастарқан жаюға болады."),
        _both("Объясни порядок шагов с учётом ситуации.", "Жағдайды ескеріп, қадамдардың ретін түсіндір."),
        _both("Проверь, выполним ли запасной план.", "Қосалқы жоспарды орындауға болатынын тексер."),
        _both("Что изменишь, если времени останется вдвое меньше?", "Уақыт екі есе қысқарса, нені өзгертесің?"),
        _both("Последовательность действий и запасной план", "Әрекеттер реті мен қосалқы жоспар"),
    ),
    "translate": (
        10, _both("Перевод с учётом контекста", "Мәнмәтінге сай аударма"),
        _both("Выбери одну фразу из примера. Предложи два варианта перевода и объясни свой выбор.",
              "Мысалдан бір сөйлемді таңда. Аударманың екі нұсқасын ұсын да, таңдауыңды түсіндір."),
        _both("Например, «at noon» передаёт время точнее, чем «днём».",
              "Мысалы, «at noon» тіркесі «күндіз» дегеннен гөрі уақытты дәлірек көрсетеді."),
        _both("Сохрани важные факты и условия.", "Маңызды деректер мен шарттарды сақта."),
        _both("Объясни, что поймёт читатель.", "Оқырманның нені түсінетінін түсіндір."),
        _both("А если адресат младше тебя?", "Ал оқырман сенен кіші болса ше?"),
        _both("Два перевода и обоснование выбора", "Екі аударма және таңдау себебі"),
    ),
    "check": (
        12, _both("Проверка фактов", "Деректерді тексеру"),
        _both("Выпиши факты и предположения по отдельности. Составь два вопроса, которые помогут принять решение.",
              "Деректер мен болжамдарды бөліп жаз. Шешім қабылдауға көмектесетін екі сұрақ құрастыр."),
        _both("Например, «зал пуст» — наблюдение. «Событие отменили» — предположение.",
              "Мысалы, «зал бос» — бақылау. «Іс-шара өтпейді» — болжам."),
        _both("Для каждого факта укажи основание в тексте.", "Әр деректің мәтіндегі негізін көрсет."),
        _both("Поясни, как ответы повлияют на решение.", "Жауаптар шешімге қалай әсер ететінін түсіндір."),
        _both("Как поступишь без ответа на один из вопросов?", "Бір сұрақ жауапсыз қалса, не істейсің?"),
        _both("Факты и два уточнения", "Деректер мен екі нақтылау сұрағы"),
    ),
    "explain": (
        15, _both("Объяснение для новичка", "Жаңадан үйренушіге түсіндіру"),
        _both("Объясни решение новичку в двух предложениях. Приведи свой учебный пример.",
              "Шешімді жаңадан үйреніп жүрген адамға екі сөйлеммен түсіндір. Өзің мысал келтір."),
        _both("Например, покажи одно действие и предложи повторить его на другом примере.",
              "Мысалы, бір әрекетті көрсетіп, оны басқа мысалда қайталауды ұсын."),
        _both("Обойдись без незнакомых терминов.", "Бейтаныс терминдер қолданба."),
        _both("Назови признак, по которому видно, что тебя поняли.", "Сені түсінгенін қандай белгі арқылы байқауға болады?"),
        _both("Как обойдёшься без картинок?", "Суретсіз қалай түсіндірер едің?"),
        _both("Короткая инструкция и проверочный вопрос", "Қысқа нұсқаулық пен тексеру сұрағы"),
    ),
    "other": (
        10, _both("Выбор решения", "Шешім таңдау"),
        _both("Предложи два варианта действий на бумаге. Выбери один и объясни, как проверишь результат.",
              "Қағазда екі әрекет нұсқасын ұсын. Біреуін таңда да, нәтижені қалай тексеретініңді түсіндір."),
        _both("Например, сравни время и доступные материалы для каждого варианта.",
              "Мысалы, әр нұсқаға қажет уақыт пен қолда бар материалдарды салыстыр."),
        _both("Свяжи выбор с условием из примера.", "Таңдауыңды мысалдағы шартпен байланыстыр."),
        _both("Предложи способ проверить результат.", "Нәтижені тексеру жолын ұсын."),
        _both("При каком условии выберешь второй вариант?", "Қай жағдайда екінші нұсқаны таңдайсың?"),
        _both("Два варианта и решение", "Екі нұсқа мен шешім"),
    ),
}


def generate(data, lang="ru"):
    """Build one editable draft, never publish or translate user-provided text."""
    context = _field(data, "context", lang, 1200)
    decision = _field(data, "decision", lang, 400)
    skill = _field(data, "skill", lang, 120)
    action = _field(data, "action", lang, 80)
    for value in (context, decision, skill, action):
        reason = unsafe_reason(value, lang)
        if reason:
            raise ValueError(reason)
    language = "kk" if lang == "kk" else "ru"
    key = _action_key(action)
    minutes, title, prompt, example, criterion1, criterion2, followup, result = _TEMPLATES.get(key, _TEMPLATES["other"])
    label = _t(lang, "Решение специалиста", "Маманның шешімі")
    return dict(
        title=f"{title[language]} · {skill}"[:160].strip(), skill=skill, action=action,
        profession="", context=context, prompt=f"{label} — «{decision}». {prompt[language]}",
        criteria=[criterion1[language], criterion2[language]], example=example[language],
        followup=followup[language], result=result[language], device="phone",
        minutes=minutes, language=language,
    )


# Shared aliases let a student search in either language even after changing the UI.
_TOPICS = {
    **TOPICS,
    "data": ("аналит", "данны", "статист", "дерек", "талдау", "талдаушы"),
    "design": ("дизайн", "график", "афиш", "плакат", "постер"),
    "it": ("информат", "информац", "техник", "компьютер", "ноутбук", "it", "ит", "цифр", "ақпарат", "технолог"),
    "translation": ("перевод", "перевест", "англ", "иностран", "язык", "аудар", "тіл", "тілі", "ағылшын", "english"),
    "law": ("право", "юрид", "юрис", "заң", "құқық", "адвокат"),
    "teaching": ("воспит", "дошкол", "дети", "детск", "сад", "тәрбие", "бала", "мектепке", "педагог"),
    "education": ("учител", "мұғалім", "обучен", "оқыту"),
}


_WHOLE_WORDS = {"ит", "it", "сад", "тіл", "тілі"}
_GROUPS = {
    "bell": ("it", "education"), "law": ("law",), "translation": ("translation",),
    "teaching": ("teaching",), "data": ("data",), "design": ("design",),
    **{slug: (slug,) for slug in TOPICS},
}
SEARCH_FIELDS = ("profession", "skill", "action", "title")


def search_terms(slug, content):
    """Expose only public labels and stems, never answer fields or hints."""
    return {
        "labels": [[row[key] for row in content.values()] for key in SEARCH_FIELDS],
        "roots": [word for group in _GROUPS.get(slug, ()) for word in _TOPICS[group]],
    }


def _words(text):
    return re.findall(r"[^\W\d_]+", _normalize(text))


def _related(words, roots):
    return any(word == root if root in _WHOLE_WORDS else word.startswith(root)
               for word in words for root in roots)


def _topics(text):
    words = _words(text)
    return {topic for topic, roots in _TOPICS.items() if _related(words, roots)}


def _fit(task, interest, action):
    """Explicit labels (either language) precede the broader profession aliases."""
    chosen = bool(action and _action_key(task["action"]) == action)
    if not interest:
        return chosen, ""
    index = task.get("search")
    for pos, key in enumerate(SEARCH_FIELDS):
        labels = index["labels"][pos] if index else [task[key]]
        for label in labels:
            if (interest in _words(label) if interest in _WHOLE_WORDS else interest in _normalize(label)):
                return chosen, task[key]
    if index:
        if _related(_words(interest), index["roots"]):
            return chosen, task["profession"]
    else:
        topics = _topics(interest)
        for key in SEARCH_FIELDS:
            if topics & _topics(task[key]):
                return chosen, task[key]
    return chosen, ""


def _time(iso):
    try:
        parsed = datetime.fromisoformat(iso) if isinstance(iso, str) else iso
    except ValueError:
        return None
    return parsed if _aware(parsed) else None


def match(tasks: list[dict], data, lang="ru", *, now=None):
    """Filter hard constraints before ranking. The read never reserves a place."""
    interest = _normalize(_field(data, "interest", lang, 160, optional=True))
    action = _action_key(_field(data, "action", lang, 80, optional=True))
    minutes, age, device = data.get("minutes"), data.get("age"), data.get("device")
    if type(minutes) is not int or not 1 <= minutes <= 1440:
        raise ValueError(_t(lang, "Укажи время от 1 до 1440 минут.", "1 мен 1440 минут аралығындағы уақытты көрсет."))
    if age is not None and (type(age) is not int or not 1 <= age <= 100):
        raise ValueError(_t(lang, "Проверь возраст.", "Жасыңды тексер."))
    if device not in ("phone", "pc"):
        raise ValueError(_t(lang, "Выбери телефон или компьютер.", "Телефонды немесе компьютерді таңда."))
    now = now or datetime.now(timezone.utc)
    if age is not None and tasks and all(
        not task.get("minAge", 14) <= age <= task.get("maxAge", 18) for task in tasks
    ):
        return {"matches": [], "alternative": _t(lang, "Для твоего возраста пока нет проб.",
                                                "Жасыңа сәйкес сынақ жоқ.")}
    scored, pc_needed, longer = [], False, []
    for task in tasks:
        if task.get("status") != "open" or task.get("remaining", 0) <= 0:
            continue
        if not task.get("approved") or not task.get("accepted"):
            continue
        if age is not None and not task.get("minAge", 14) <= age <= task.get("maxAge", 18):
            continue
        deadline, reply = _time(task.get("deadline")), _time(task.get("replyBy"))
        if not deadline or not reply or now >= deadline or reply <= deadline:
            continue
        duration = task["minutes"]
        if duration < 1 or now + timedelta(minutes=duration) >= deadline:
            continue
        if task.get("device") not in ("phone", "pc"):
            continue
        chosen, label = _fit(task, interest, action)
        relevant = (not action or chosen) and (not interest or bool(label))
        if task["device"] == "pc" and device == "phone":
            if relevant:
                pc_needed = True
            continue
        if duration > minutes:
            if relevant:
                longer.append(duration)
            continue
        if chosen:
            why = _t(lang, f"Выбрано действие «{task['action']}»", f"«{task['action']}» әрекетін таңдадың")
        elif label:
            why = _t(lang, f"По твоему интересу — «{label}»", f"Қызығушылығыңа сай — «{label}»")
        elif device == "phone":
            why = _t(lang, "Можно выполнить с телефона", "Телефонмен орындауға болады")
        else:
            why = _t(lang, "Подходит для компьютера", "Компьютермен орындауға болады")
        why += f" · {duration} мин"
        score = (not chosen, not bool(label), label != task["profession"], duration, task["id"])
        scored.append((score, {"id": task["id"], "why": why, "exact": relevant}))
    scored.sort(key=lambda row: row[0])
    alternative = ""
    exact = False
    if scored:
        missed_action, missed_interest, *_ = scored[0][0]
        exact = (not action or not missed_action) and (not interest or not missed_interest)
    suggestion = {}
    if longer and not exact:
        minimum = min(longer)
        suggestion["minMinutes"] = minimum
        alternative = _t(lang, f"Для подходящей пробы нужно хотя бы {minimum} мин.",
                         f"Саған сай сынаққа кемінде {minimum} минут қажет.")
    elif pc_needed and not exact:
        alternative = _t(lang, "Для этой пробы нужен компьютер. Заранее уточни, где он доступен.",
                         "Бұл сынаққа компьютер қажет. Оны қайда қолдануға болатынын алдын ала сұра.")
    elif not scored:
        alternative = _t(lang, "Нет доступных проб с этими условиями. Измени время или устройство.",
                         "Осы шарттарға сай сынақ жоқ. Уақытты немесе құрылғыны өзгерт.")
    elif not exact:
        alternative = _t(lang, "Точного совпадения нет. Эти пробы подходят по времени и устройству.",
                         "Дәл сәйкестік жоқ. Бұл сынақтар уақытыңа және құрылғыңа сәйкес келеді.")
    return {"matches": [entry for _, entry in scored], "alternative": alternative, **suggestion}


def ready_times(count=6, seconds_per_start=30, seconds_to_boot=120):
    """One person's successive starts, then independent background boot processes."""
    return tuple(i * seconds_per_start + seconds_to_boot for i in range(1, count + 1))


def self_check(task: dict, data, lang="ru"):
    """Hints become available after an attempt. No grade, review or contact event."""
    for field in ("solution", "reason", "check"):
        value = _field(data, field, lang, 3000)
        if not any(char.isalnum() for char in value):
            raise ValueError(_t(lang, "Заполни все три поля своими словами.", "Үш өрісті де өз сөзіңмен толтыр."))
        if contains_contact(value):
            raise ValueError(unsafe_reason(value, lang))
    slug = task.get("slug")
    if slug in _HINTS:
        return {"text": _HINTS[slug][lang]}
    if slug == "bell":
        times = ready_times()
        clock = ", ".join(f"{s // 60}:{s % 60:02}" for s in times)
        ready = sum(t <= 4 * 60 for t in times)
        text = _t(
            lang,
            f"Сравни моменты готовности по порядку — {clock}. На запуски уходит 6 × 30 секунд, "
            f"затем последнему ноутбуку нужны ещё 2 минуты. До звонка есть минута запаса. "
            f"За 4 минуты готовы {ready} из 6. Как распределишь работу на доступных ноутбуках?",
            f"Дайын болу уақыттарын ретімен салыстыр — {clock}. Қосуға 6 × 30 секунд, содан кейін "
            f"соңғы ноутбукқа тағы 2 минут керек. Қоңырауға дейін бір минут артық қалады. "
            f"4 минутта 6 ноутбуктың {ready}-еуі дайын. Дайын ноутбуктарды қалай бөліп бересің?",
        )
    elif slug == "translation":
        text = _t(
            lang,
            "Вариант Б ближе по смыслу. Сверь три детали — занятие в пятницу, участие бесплатное, "
            "записаться нужно до вечера четверга. Читатель поймёт, что сделать заранее?",
            "Ә нұсқасы мағынасы жағынан жақын. Үш деректі тексер — сабақ жұма күні өтеді, қатысу тегін, "
            "бейсенбі күні кешке дейін тіркелу керек. Оқырман алдын ала не істеу керегін түсіне ме?",
        )
    elif slug == "law":
        text = _t(
            lang,
            "Житель сообщает, что в девять фонарь не горел. Причина и планы ремонта неизвестны. "
            "Помогают ли оба твоих вопроса выяснить недостающее, не обвиняя людей?",
            "Тұрғынның айтуынша, сағат тоғызда шам жанбаған. Себебі мен жөндеу жоспары белгісіз. "
            "Екі сұрағың да ешкімді кінәламай, жетіспейтін деректі анықтауға көмектесе ме?",
        )
    elif slug == "data":
        text = _t(lang, "В оба дня прибавилось по 4 человека. Во вторник это 4 из 8, или 50%, в пятницу 4 из 20, или 20%. Уточни, в чём разница.",
                  "Екі күні де 4 адамнан қосылды. Сейсенбіде 8 адамның 4-еуі, яғни 50%, жұмада 20 адамның 4-еуі, яғни 20%. Айырмасын түсіндір.")
    elif slug == "design":
        text = _t(lang, "Прикрой афишу через пять секунд. Вспомни название, пятницу, 16:00, актовый зал и свободный вход. Что стоит выделить лучше?",
                  "Бес секундтан кейін мәтінді жауып қой. Атауы, жұма күні, 16:00, мәжіліс залы және тегін кіру есіңде қалды ма? Нені айқындау керек?")
    elif slug == "teaching":
        text = _t(
            lang,
            "Возможный признак пары — одинаковая форма. Может ли ребёнок найти следующую пару "
            "самостоятельно, без чтения и подсказки? Проверь на вымышленных карточках.",
            "Бір белгі ретінде пішіні бірдей суреттерді алуға болады. Бала келесі жұпты мәтін оқымай "
            "және көмексіз өзі таба ала ма? Ойша құрастырған суреттермен тексер.",
        )
    else:
        criteria = " ".join(task.get("criteria") or [])
        text = _t(
            lang,
            f"Найди в своём ответе подтверждение каждого критерия. {criteria} Что изменишь при другом условии?",
            f"Жауабыңнан әр өлшемге дәлел тап. {criteria} Шарт өзгерсе, нені өзгертесің?",
        )
    return {"text": text}
