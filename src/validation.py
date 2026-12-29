from datetime import date


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_fields(data, required, optional=()):
    require(isinstance(data, dict), "Expected JSON object")

    missing = set(required) - data.keys()
    extra = data.keys() - set(required) - set(optional)

    require(not missing, f"Missing fields: {', '.join(sorted(missing))}")
    require(not extra, f"Unknown fields: {', '.join(sorted(extra))}")


def is_integer(value, minimum=0):
    return type(value) is int and value >= minimum


def is_string(value):
    return isinstance(value, str) and bool(value.strip())


def validate_date(value):
    require(is_string(value), "Invalid date")

    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Invalid date: {value}") from None

    require(parsed.isoformat() == value, f"Invalid date format: {value}")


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
            "Invalid required_doctors"
        )

    qualifications = settings.get("required_qualifications", {})

    require(isinstance(qualifications, dict), "Invalid qualifications")

    for name, minimum in qualifications.items():
        require(is_string(name), "Invalid qualification name")
        require(is_integer(minimum), "Invalid qualification count")


def validate_rule(rule, doctor_ids):
    require(isinstance(rule, dict), "Invalid rule")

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
        f"Unknown rule type: {rule_type}"
    )

    required, optional = definitions[rule_type]

    check_fields(rule, required | {"type"}, optional)

    for key in ["doctors", "companions"]:
        if key in rule:
            values = rule[key]

            require(
                isinstance(values, list) and bool(values),
                f"Invalid {key}"
            )

            for value in values:
                require(
                    is_string(value) and value in doctor_ids,
                    f"Unknown doctor: {value}"
                )

    if "doctor" in rule:
        require(
            is_string(rule["doctor"]) and rule["doctor"] in doctor_ids,
            "Unknown doctor"
        )

    if rule_type == "forbidden_pair":
        require(
            len(rule["doctors"]) == 2 and len(set(rule["doctors"])) == 2,
            "Forbidden pair requires two different doctors"
        )

    if rule_type == "required_companion":
        require(
            rule["doctor"] not in rule["companions"],
            "Doctor cannot be their own companion"
        )

    for key in ["min", "max"]:
        if key in rule:
            require(is_integer(rule[key]), f"Invalid {key}")

    if rule_type == "shift_count":
        require("min" in rule or "max" in rule, "Missing min or max")

    if "min" in rule and "max" in rule:
        require(rule["min"] <= rule["max"], "Min cannot exceed max")

    if "period" in rule:
        require(rule["period"] in ["total", "week"], "Invalid period")

    for key in ["from", "to"]:
        if key in rule:
            require(rule[key] in ["day", "night"], "Invalid shift type")

    if "shift_types" in rule:
        require(
            isinstance(rule["shift_types"], list)
            and all(item in ["day", "night"] for item in rule["shift_types"]),
            "Invalid shift types"
        )

    if "weekdays" in rule:
        require(
            isinstance(rule["weekdays"], list)
            and all(
                is_integer(day) and day <= 6
                for day in rule["weekdays"]
            ),
            "Invalid weekdays"
        )

    for key in ["dates", "except_dates"]:
        if key in rule:
            require(isinstance(rule[key], list), f"Invalid {key}")

            for value in rule[key]:
                validate_date(value)

    for key in ["start_date", "end_date"]:
        if key in rule:
            validate_date(rule[key])

    if "start_date" in rule and "end_date" in rule:
        require(
            rule["start_date"] <= rule["end_date"],
            "Invalid date range"
        )


def validate_config(data):
    check_fields(
        data,
        ["start_date", "days", "doctors", "staffing"],
        ["rules", "weekend_staffing"]
    )

    validate_date(data["start_date"])

    require(is_integer(data["days"], 1), "Days must be positive")
    require(isinstance(data["doctors"], list), "Invalid doctors")

    doctor_ids = set()

    for doctor in data["doctors"]:
        check_fields(
            doctor,
            ["id", "name"],
            ["qualifications", "preferred_shift"]
        )

        require(is_string(doctor["id"]), "Invalid doctor ID")
        require(is_string(doctor["name"]), "Invalid doctor name")
        require(doctor["id"] not in doctor_ids, "Duplicate doctor ID")

        qualifications = doctor.get("qualifications", [])

        require(
            isinstance(qualifications, list)
            and all(is_string(item) for item in qualifications),
            "Invalid doctor qualifications"
        )

        require(
            doctor.get("preferred_shift") in [None, "day", "night"],
            "Invalid preferred shift"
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

    require(isinstance(rules, list), "Rules must be a list")

    for rule in rules:
        validate_rule(rule, doctor_ids)