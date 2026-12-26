import hashlib
import json

from app.ml.interfaces import FeatureInput
from app.schemas.prediction import RiskLevel


def deterministic_score(
    features: FeatureInput,
    namespace: str,
) -> float:
    payload = json.dumps(
        features,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    digest = hashlib.sha256(
        f"{namespace}:{payload}".encode(),
    ).digest()

    value = int.from_bytes(digest[:8], byteorder="big")

    return value / ((1 << 64) - 1)


def academic_risk_level(
    pass_rate: float,
) -> RiskLevel:
    if pass_rate < 0.40:
        return "high"

    if pass_rate < 0.70:
        return "medium"

    return "low"


def dropout_risk_level(
    dropout_probability: float,
) -> RiskLevel:
    if dropout_probability < 0.30:
        return "low"

    if dropout_probability < 0.70:
        return "medium"

    return "high"
