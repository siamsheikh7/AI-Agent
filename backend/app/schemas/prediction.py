
from pydantic import BaseModel, Field, ValidationInfo, field_validator


class CKDPredictionRequest(BaseModel):

    age: float | None = Field(default=None, ge=0, le=120)
    bp: float | None = None
    sg: float | None = None
    al: float | None = None
    su: float | None = None
    bgr: float | None = None
    bu: float | None = None
    sc: float | None = None
    sod: float | None = None
    pot: float | None = None
    hemo: float | None = None
    pcv: float | None = None
    wc: float | None = None
    rc: float | None = None

    rbc: str | None = None
    pc: str | None = None
    pcc: str | None = None
    ba: str | None = None
    htn: str | None = None
    dm: str | None = None
    cad: str | None = None
    appet: str | None = None
    pe: str | None = None
    ane: str | None = None

    @field_validator(
        "bp", "sg", "al", "su", "bgr", "bu", "sc", "sod",
        "pot", "hemo", "pcv", "wc", "rc",
    )
    @classmethod
    def validate_numeric_feature(cls, value: float | None) -> float | None:
        if value is not None and value < 0:
            raise ValueError("Numeric CKD features cannot be negative.")
        return value

    @field_validator("sg")
    @classmethod
    def validate_specific_gravity(cls, value: float | None) -> float | None:
        if value is not None and not (1 <= value <= 1.03):
            raise ValueError("Specific gravity must be between 1 and 1.03.")
        return value

    @field_validator(
        "rbc", "pc", "pcc", "ba", "htn", "dm", "cad", "appet", "pe", "ane",
    )
    @classmethod
    def validate_categorical_feature(
        cls,
        value: str | None,
        info: ValidationInfo,
    ) -> str | None:
        if value is None:
            return value
        allowed = {
            "rbc": {"normal", "abnormal"},
            "pc": {"normal", "abnormal"},
            "pcc": {"present", "notpresent"},
            "ba": {"present", "notpresent"},
            "htn": {"yes", "no"},
            "dm": {"yes", "no"},
            "cad": {"yes", "no"},
            "appet": {"good", "poor"},
            "pe": {"yes", "no"},
            "ane": {"yes", "no"},
        }
        normalized = value.strip().lower()
        field_name = info.field_name
        permitted = allowed.get(field_name, set())
        if normalized not in permitted:
            raise ValueError(
                f"Invalid value for {field_name}. "
                f"Expected one of: {', '.join(sorted(permitted))}."
            )
        return normalized


class CKDPredictionResponse(BaseModel):

    prediction: str
    ckd_probability: float
    notckd_probability: float
    disclaimer: str
