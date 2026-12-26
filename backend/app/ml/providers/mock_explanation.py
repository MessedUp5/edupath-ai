from app.ml.interfaces import FeatureInput
from app.ml.providers.mock_utils import deterministic_score
from app.schemas.prediction import (
    FeatureContribution,
    PredictionExplanation,
)


def build_mock_explanation(
    features: FeatureInput,
    prediction: float,
    output_label: str,
) -> PredictionExplanation:
    base_value = 0.5

    feature_names = sorted(features)

    if not feature_names:
        return PredictionExplanation(
            method="mock",
            output_label=output_label,
            output_space="probability",
            base_value=prediction,
            features=[],
        )

    difference = prediction - base_value

    raw_contributions = [
        deterministic_score(
            {name: features[name]},
            namespace=f"explanation:{output_label}",
        )
        - 0.5
        for name in feature_names
    ]

    adjustment = (difference - sum(raw_contributions)) / len(feature_names)

    contributions = [round(value + adjustment, 6) for value in raw_contributions]

    contributions[-1] = round(
        difference - sum(contributions[:-1]),
        6,
    )

    feature_contributions = [
        FeatureContribution(
            feature=name,
            value=features[name],
            contribution=contribution,
        )
        for name, contribution in zip(
            feature_names,
            contributions,
            strict=True,
        )
    ]

    feature_contributions.sort(
        key=lambda item: abs(item.contribution),
        reverse=True,
    )

    return PredictionExplanation(
        method="mock",
        output_label=output_label,
        output_space="probability",
        base_value=base_value,
        features=feature_contributions,
    )
