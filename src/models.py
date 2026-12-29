from dataclasses import dataclass, field
from datetime import date


@dataclass
class Doctor:
    id: str
    name: str
    qualifications: set[str] = field(default_factory=set)
    preferred_shift: str | None = None


@dataclass
class Shift:
    day: date
    shift_type: str
    required_doctors: int
    required_qualifications: dict[str, int] = field(default_factory=dict)