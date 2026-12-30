from datetime import date


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_fields(data, required, optional=()):
    require(isinstance(data, dict), "Očekáván JSON objekt.")

    missing = set(required) - data.keys()
    extra = data.keys() - set(required) - set(optional)

    require(not missing, f"Chybějící položky: {', '.join(sorted(missing))}")
    require(not extra, f"Neznámé položky: {', '.join(sorted(extra))}")


def is_integer(value, minimum=0):
    return type(value) is int and value >= minimum


def is_string(value):
    return isinstance(value, str) and bool(value.strip())


def validate_date(value):
    require(is_string(value), "Neplatné datum.")

    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Neplatné datum: {value}") from None

    require(parsed.isoformat() == value, f"Neplatný formát data: {value}")


def validate_staffing(settings, required=True):
    fields = ["required_doctors"] if required else []

    check_fields(
        settings,
        fields,
        ["required_doctors", "required_qualifications"]
    )

    if "required_doctors" in settings:
        require(
            is_integer(settings["required_doctors"]),
            "Neplatný požadovaný počet lékařů (required_doctors)."
        )

    qualifications = settings.get("required_qualifications", {})

    require(isinstance(qualifications, dict), "Neplatné kvalifikace.")

    for name, minimum in qualifications.items():
        require(is_string(name), "Neplatný název kvalifikace.")
        require(is_integer(minimum), "Neplatný počet kvalifikovaných lékařů.")


def validate_rule(rule, doctor_ids):
    require(isinstance(rule, dict), "Neplatné pravidlo.")

    filters = {
        "dates", "except_dates", "weekdays",
        "start_date", "end_date", "shift_types"
    }

    definitions = {
        "max_shifts_per_day": ({"max"}, set()),
        "unavailable": ({"doctors"}, filters),
        "forbidden_transition": ({"from", "to"}, {"doctors"}),
        "forbidden_pair": ({"doctors"}, filters),
        "required_companion": ({"doctor", "companions"}, filters),
        "shift_count": ({"doctors"}, filters | {"min", "max", "period"}),
        "max_consecutive_days": ({"doctors", "max"}, set())
    }

    rule_type = rule.get("type")

    require(
        isinstance(rule_type, str) and rule_type in definitions,
        f"Neznámý typ pravidla: {rule_type}"
    )

    required, optional = definitions[rule_type]

    check_fields(rule, required | {"type"}, optional)

    for key in ["doctors", "companions"]:
        if key in rule:
            values = rule[key]

            require(
                isinstance(values, list) and bool(values),
                f"Neplatná položka: {key}"
            )

            for value in values:
                require(
                    is_string(value) and value in doctor_ids,
                    f"Neznámý lékař: {value}"
                )

    if "doctor" in rule:
        require(
            is_string(rule["doctor"]) and rule["doctor"] in doctor_ids,
            "Neznámý lékař."
        )

    if rule_type == "forbidden_pair":
        require(
            len(rule["doctors"]) == 2 and len(set(rule["doctors"])) == 2,
            "Zakázaná dvojice musí obsahovat dva různé lékaře."
        )

    if rule_type == "required_companion":
        require(
            rule["doctor"] not in rule["companions"],
            "Lékař nemůže být vlastním spolupracovníkem."
        )

    for key in ["min", "max"]:
        if key in rule:
            require(is_integer(rule[key]), f"Neplatná hodnota: {key}")

    if rule_type == "shift_count":
        require(
            "min" in rule or "max" in rule,
            "Chybí minimální nebo maximální počet směn (min nebo max)."
        )

    if "min" in rule and "max" in rule:
        require(
            rule["min"] <= rule["max"],
            "Minimum nesmí být vyšší než maximum."
        )

    if "period" in rule:
        require(
            rule["period"] in ["total", "week"],
            "Neplatné období (period)."
        )

    for key in ["from", "to"]:
        if key in rule:
            require(
                rule[key] in ["day", "night"],
                f"Neplatný typ směny ({key})."
            )

    if "shift_types" in rule:
        require(
            isinstance(rule["shift_types"], list)
            and all(item in ["day", "night"] for item in rule["shift_types"]),
            "Neplatné typy směn (shift_types)."
        )

    if "weekdays" in rule:
        require(
            isinstance(rule["weekdays"], list)
            and all(
                is_integer(day) and day <= 6
                for day in rule["weekdays"]
            ),
            "Neplatné dny v týdnu (weekdays)."
        )

    for key in ["dates", "except_dates"]:
        if key in rule:
            require(isinstance(rule[key], list), f"Neplatná položka: {key}")

            for value in rule[key]:
                validate_date(value)

    for key in ["start_date", "end_date"]:
        if key in rule:
            validate_date(rule[key])

    if "start_date" in rule and "end_date" in rule:
        require(
            rule["start_date"] <= rule["end_date"],
            "Neplatný rozsah dat."
        )


def validate_config(data):
    check_fields(
        data,
        ["start_date", "days", "doctors", "staffing"],
        ["rules", "weekend_staffing", "description"]
    )

    if "description" in data:
        require(
            isinstance(data["description"], str),
            "Popis konfigurace (description) musí být text."
        )

    validate_date(data["start_date"])

    require(
        is_integer(data["days"], 1),
        "Počet dní musí být kladné celé číslo."
    )

    require(isinstance(data["doctors"], list), "Neplatný seznam lékařů.")

    doctor_ids = set()

    for doctor in data["doctors"]:
        check_fields(
            doctor,
            ["id", "name"],
            ["qualifications", "preferred_shift"]
        )

        require(is_string(doctor["id"]), "Neplatné ID lékaře.")
        require(is_string(doctor["name"]), "Neplatné jméno lékaře.")
        require(doctor["id"] not in doctor_ids, "Duplicitní ID lékaře.")

        qualifications = doctor.get("qualifications", [])

        require(
            isinstance(qualifications, list)
            and all(is_string(item) for item in qualifications),
            "Neplatné kvalifikace lékaře."
        )

        require(
            doctor.get("preferred_shift") in [None, "day", "night"],
            "Neplatná preferovaná směna (preferred_shift)."
        )

        doctor_ids.add(doctor["id"])

    check_fields(data["staffing"], ["day", "night"])

    for settings in data["staffing"].values():
        validate_staffing(settings)

    weekend = data.get("weekend_staffing", {})

    check_fields(weekend, [], ["day", "night"])

    for settings in weekend.values():
        validate_staffing(settings, required=False)

    rules = data.get("rules", [])

    require(isinstance(rules, list), "Pravidla musí být seznam.")

    for rule in rules:
        validate_rule(rule, doctor_ids)