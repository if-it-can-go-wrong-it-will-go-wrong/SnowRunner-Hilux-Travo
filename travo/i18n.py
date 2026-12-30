"""Localize UI strings in the independent Travo package. Never touch vehicle/socket IDs."""

import re
from pathlib import Path

catalog = {}
fields = {}


def text(uid, en, ru):
    k = "UI_TRVC_" + uid
    en, ru = (s.replace(" | ", " · ") for s in (en, ru))
    assert not any(c in en + ru for c in "[]|")
    assert k not in catalog or catalog[k] == (en, ru)
    assert all(
        s and '"' not in s and "\n" not in s and not re.search("[ЇїЄєІіҐґ]", s) for s in (en, ru)
    )
    catalog[k] = (en, ru)
    return k


def item(stem, uid, en, ru, ed, rd):
    fields.setdefault(stem, []).append((text(uid, en, ru), text(uid + "_DESC", ed, rd)))


item(
    "travo_copy",
    "HILUX",
    "Toyota Hilux Camper",
    "Toyota Hilux Camper",
    "A left-hand-drive expedition pickup based on Hilux 2026 by CarlosTrevino. Choose a diesel engine, switchable 4WD and a QIAN TP03 or TP07 camper.",
    "Экспедиционный пикап с левым рулём на основе Hilux 2026 от CarlosTrevino. На выбор два дизельных двигателя, подключаемый полный привод и жилые модули QIAN TP03 и TP07.",
)
item(
    "trv_engines_hilux",
    "1GD",
    "Toyota 1GD-FTV 2.8 D-4D",
    "Toyota 1GD-FTV 2.8 D-4D",
    "150 kW (204 PS), 500 Nm at 1600–2800 rpm.",
    "150 кВт (204 л. с.), 500 Н·м при 1600–2800 об/мин.",
)
item(
    "trv_engines_hilux",
    "2GD",
    "Toyota 2GD-FTV 2.4 D-4D",
    "Toyota 2GD-FTV 2.4 D-4D",
    "110 kW (150 PS), 400 Nm.",
    "110 кВт (150 л. с.), 400 Н·м.",
)
item(
    "trv_gearboxes_hl",
    "6AT",
    "Toyota AC60F 6AT",
    "Toyota AC60F, 6-ступ. АКП",
    "Six-speed automatic. Final drive ratio 3.909.",
    "Шестиступенчатая автоматическая коробка передач. Главная пара 3,909.",
)
for mm, diam in [(0, 33), (50, 35), (90, 40)]:
    item(
        "trv_s_mod_scout",
        "LIFT" + str(mm),
        f"Hilux suspension +{mm} mm" if mm else "Hilux stock suspension",
        f"Подвеска Hilux +{mm} мм" if mm else "Штатная подвеска Hilux",
        f"Fits Travo tyres up to {diam} inches.",
        "Подходит для шин Travo диаметром до %d дюймов." % diam,
    )
item(
    "trv_2wd",
    "2WD",
    "Hilux 4x2 rear-wheel drive",
    "Задний привод Hilux 4x2",
    "Rear-wheel drive only.",
    "Тяга передаётся только на задние колёса.",
)
item(
    "trv_4wd",
    "4WD",
    "Hilux switchable 4WD",
    "Подключаемый полный привод Hilux",
    "Switch between rear-wheel drive and four-wheel drive on the trail.",
    "Позволяет подключать и отключать передний мост в пути.",
)
for stem, uid, en, ru, ed, rd in [
    (
        "antivuelvo_original",
        "BAR",
        "Sports bar",
        "Дуга кузова",
        "Factory Hilux sports bar for the pickup bed.",
        "Штатная дуга для кузова Hilux.",
    ),
    (
        "bumper2",
        "RIVAL",
        "Rival bumper",
        "Бампер Rival",
        "Rival front bumper for the Hilux.",
        "Передний бампер Rival для Hilux.",
    ),
    (
        "cajon_original",
        "BED",
        "Factory pickup bed",
        "Штатный кузов",
        "Required to fit a QIAN camper.",
        "Необходим для установки жилого модуля QIAN.",
    ),
    (
        "decoracion_laterales",
        "TRIM",
        "Door trim",
        "Накладки на двери",
        "Side mouldings for the cab doors.",
        "Молдинги для боковых дверей кабины.",
    ),
    (
        "emblema1",
        "BADGE",
        "Factory badge",
        "Штатная эмблема",
        "Factory tailgate badge.",
        "Штатная эмблема на заднем борту.",
    ),
    (
        "emblema2",
        "RUGGED",
        "Rugged X badge",
        "Эмблема Rugged X",
        "Rugged X tailgate badge.",
        "Эмблема Rugged X на заднем борту.",
    ),
    (
        "emblemas_frontales",
        "FRONT",
        "Front badges",
        "Передние эмблемы",
        "Factory Hilux front badges.",
        "Штатные передние эмблемы Hilux.",
    ),
    (
        "emblema_latearales_cajon",
        "SIDES",
        "Bed side badges",
        "Эмблемы на бортах",
        "Badges for the rear quarter panels.",
        "Эмблемы на боковых бортах кузова.",
    ),
    (
        "faro_delantero_originales",
        "LAMPS",
        "LED headlights",
        "Светодиодные фары",
        "Factory Hilux LED headlights.",
        "Штатные передние фары Hilux.",
    ),
    (
        "parachoques_original",
        "BUMPER",
        "Factory bumper",
        "Штатный бампер",
        "Factory Hilux front bumper.",
        "Штатный передний бампер Hilux.",
    ),
    (
        "pinpina",
        "CANS",
        "Fuel cans | 80 L",
        "Канистры | 80 л",
        "Carries 80 L of extra fuel. Requires the roof rack.",
        "Дополнительные 80 л топлива. Требуется багажник на крыше.",
    ),
    (
        "plataforma",
        "PLATFORM",
        "Cargo platform",
        "Грузовая платформа",
        "Cargo platform for the Hilux.",
        "Грузовая платформа для Hilux.",
    ),
    (
        "rack",
        "RACK",
        "Roof rack",
        "Багажник на крышу",
        "Roof rack with mounting points for fuel cans.",
        "Багажник с креплениями для канистр.",
    ),
    (
        "snorkelhilux",
        "AIR",
        "Hilux snorkel",
        "Шноркель Hilux",
        "Raised air intake for the Hilux.",
        "Высокий воздухозаборник для Hilux.",
    ),
    (
        "tapacajon",
        "COVER",
        "Bed cover",
        "Крышка кузова",
        "Factory cover for the pickup bed.",
        "Штатная крышка грузового отсека Hilux.",
    ),
]:
    item("trv_" + stem, uid, en, ru, ed, rd)
for k, (en, ru, ed, rd) in enumerate(
    [
        (
            "Travo winch",
            "Лебёдка Travo",
            "Standard winch with a 14 m cable.",
            "Штатная лебёдка с тросом длиной 14 м.",
        ),
        (
            "Extended winch",
            "Удлинённая лебёдка",
            "A 25 m cable reaches more distant anchors.",
            "Трос длиной 25 м для удалённых точек крепления.",
        ),
        (
            "High-power winch",
            "Мощная лебёдка",
            "Heavy-duty motor and a 14 m cable.",
            "Усиленный привод и трос длиной 14 м.",
        ),
        (
            "Advanced winch",
            "Улучшенная лебёдка",
            "Heavy-duty motor and a 25 m cable.",
            "Усиленный привод и трос длиной 25 м.",
        ),
        (
            "Autonomous winch",
            "Автономная лебёдка",
            "Works with the engine off. Cable length 60 m.",
            "Работает при выключенном двигателе. Длина троса 60 м.",
        ),
    ]
):
    item("trv_winches_mod_scout", "WINCH" + str(k), en, ru, ed, rd)
item(
    "trv_wheels_scout1",
    "OE31",
    "Travo OE 31 R18",
    "Travo OE 31 R18",
    "Factory tyres, 265/60 R18.",
    "Штатные шины 265/60 R18.",
)
item(
    "trv_wheels_scout1",
    "RIM18",
    "Factory R18",
    "Штатные R18",
    "18-inch Hilux wheels.",
    "18-дюймовые диски Hilux.",
)
for diameter, width, rim in [(33, 285, 9), (35, 315, 10), (37, 315, 10)]:
    ident = "AT" + str(diameter)
    e = "Travo " + ident + " R17"
    w = f"{ident} 17x{rim}"
    item(
        "trv_" + ident.lower(),
        ident,
        e,
        e,
        f"{width} mm wide. Arctic Trucks 17x{rim} wheels.",
        f"Ширина {width} мм. Диски Arctic Trucks 17x{rim}.",
    )
    item(
        "trv_" + ident.lower(),
        ident + "_RIM",
        w,
        w,
        "17-inch Arctic Trucks wheels.",
        "17-дюймовые диски Arctic Trucks.",
    )


item(
    "trv_at39", "AT40", "Travo AT40 M/T R17", "Travo AT40 M/T R17",
    "40x13.50 R17. Open tread for deep mud and loose snow. Requires +90 mm suspension.",
    "40x13.50 R17. Крупные грунтозацепы для грязи и рыхлого снега. Нужна подвеска +90 мм.",
)
item(
    "trv_at39", "AT40_RIM", "AT40 Silver 17x12", "AT40 17x12, серебристые",
    "Deep-dish alloy wheels inspired by the Icelandic Hilux AT40.",
    "Литые диски с глубокой полкой по образцу исландского Hilux AT40.",
)


def action(tp):
    return text(
        "TP" + tp + "_ACTION", f"TP{tp} · Raise / lower roof", f"TP{tp} · Поднять / опустить"
    )


for tp in ("03", "07"):
    action(tp)
    for mass in (450, 800):
        en = "Loaded" if mass == 800 else "Base"
        ru = (
            "Жилой модуль с грузом и жёсткими стенками."
            if mass == 800
            else "Базовый жилой модуль с жёсткими стенками."
        )
        bed = "2000 × 1550" if tp == "03" else "2000 × 1780"
        item(
            f"trv_tp{tp}_{mass}",
            f"TP{tp}_{mass}",
            f"QIAN TP{tp} | {mass} kg",
            f"QIAN TP{tp} | {mass} кг",
            f"{en} camper with folding hard walls. Mattress {bed} mm. Park outside, start the engine and select QIAN TP{tp} in Functions. Select it again to close.",
            f"{ru} Матрас {bed} мм. Вне гаража остановитесь, запустите двигатель и выберите QIAN TP{tp} в меню «Функции». Повторите для складывания.",
        )


def convert(n, buf):
    stem = Path(n).stem
    if stem not in fields:
        return buf
    i = iter(fields[stem])

    def edit(m):
        pair = next(i)
        s = m.group(0)
        for key, val in zip(("UiName", "UiDesc"), pair):
            s, count = re.subn(r"(\b" + key + r'\s*=\s*")[^"]*"', r"\1" + val + '"', s)
            assert count == 1, (n, s)
        return s

    result, count = re.subn(r"<UiDesc\b[^>]*>", edit, buf.decode("utf8"))
    assert count == len(fields[stem]), (n, count)
    return result.encode("utf8")


def files():
    return {
        "texts/strings_" + lang + ".str": (
            "\ufeff"
            + "".join(k + '\t\t\t\t"' + pair[i] + '"\r\n' for k, pair in sorted(catalog.items()))
        ).encode("utf-16le")
        for i, lang in enumerate(("english", "russian"))
    }


def verify(z):
    refs = set()
    for n in z.namelist():
        if not n.endswith(".xml"):
            continue
        for value in re.findall(
            r'\b(?:UiName|UiDesc|LocaleUid)\s*=\s*"([^"]+)"', z.read(n).decode("utf8")
        ):
            assert value.startswith("UI_"), (n, value)
            if value.startswith("UI_TRVC_"):
                refs.add(value)
    assert set(catalog) == refs, (set(catalog) - refs, refs - set(catalog))
    for n, raw in files().items():
        assert z.read(n) == raw
        translated = dict(re.findall(r'^(\S+)\s+"([^"]+)"\r?$', raw.decode("utf16"), re.M))
        assert set(translated) == refs and len(set(k for k in translated)) == len(refs)
    return len(refs)
