from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.session import get_db
from app.main import create_app
from app.ml.registry import (
    create_provider_registry,
    get_provider_registry,
)
from app.repositories.ml_model import MLModelRepository
from app.repositories.prediction import PredictionRepository
from app.schemas.prediction import (
    AcademicPredictionResponse,
    DropoutPredictionResponse,
)

BASE_URL = "/api/v1/predictions"

FEATURES = {
    "curricular_units_enrolled": 6,
    "curricular_units_approved": 4,
    "curricular_units_grade": 12.5,
}


@pytest.fixture
def providers():
    return create_provider_registry(
        Settings(
            environment="testing",
            ml_provider="mock",
        ),
    )


@pytest.fixture
def application(db_session, providers):
    app = create_app()

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_provider_registry] = lambda: providers

    yield app

    app.dependency_overrides.clear()


@pytest.fixture
def client(application):
    with TestClient(application) as client:
        yield client


@pytest.fixture
def student(client):
    response = client.post(
        "/api/v1/students",
        json={
            "student_code": f"TEST-{uuid4().hex}",
            "first_name": "Demo",
            "last_name": "Student",
        },
    )

    assert response.status_code == 201

    return response.json()


@pytest.fixture
def payload(student):
    return {
        "student_id": student["id"],
        "features": FEATURES.copy(),
    }


def test_academic_prediction(client, payload):
    response = client.post(
        f"{BASE_URL}/academic",
        json=payload,
    )

    assert response.status_code == 201

    prediction = AcademicPredictionResponse.model_validate(
        response.json(),
    )

    assert str(prediction.student_id) == payload["student_id"]
    assert prediction.model.model_type == "academic"
    assert prediction.model.is_mock is True
    assert prediction.result.predicted_pass_rate == 0.6488
    assert prediction.result.risk_level == "medium"
    assert prediction.explanation_available is True


def test_dropout_prediction(client, payload):
    response = client.post(
        f"{BASE_URL}/dropout",
        json=payload,
    )

    assert response.status_code == 201

    prediction = DropoutPredictionResponse.model_validate(
        response.json(),
    )

    assert str(prediction.student_id) == payload["student_id"]
    assert prediction.model.model_type == "dropout"
    assert prediction.model.is_mock is True
    assert prediction.result.dropout_probability == 0.9066
    assert prediction.result.risk_level == "high"
    assert prediction.result.predicted_class == "dropout"
    assert prediction.explanation_available is True


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_prediction_is_persisted(
    client,
    payload,
    db_session,
    endpoint,
):
    from uuid import UUID

    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json=payload,
    )

    assert response.status_code == 201

    data = response.json()

    repository = PredictionRepository(db_session)

    db_session.expire_all()

    stored = repository.get_by_id(
        UUID(data["id"]),
    )

    assert stored is not None
    assert str(stored.student_id) == data["student_id"]
    assert str(stored.model_id) == data["model"]["id"]
    assert stored.result == data["result"]
    assert stored.input_features == payload["features"]
    assert stored.explanation is not None


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_missing_student(client, endpoint):
    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json={
            "student_id": str(uuid4()),
            "features": FEATURES,
        },
    )

    assert response.status_code == 404
    assert response.json()["code"] == "STUDENT_NOT_FOUND"


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_inactive_student(
    client,
    student,
    payload,
    endpoint,
):
    response = client.delete(
        f"/api/v1/students/{student['id']}",
    )

    assert response.status_code == 204

    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json=payload,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "STUDENT_INACTIVE"


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_empty_features(client, payload, endpoint):
    payload["features"] = {}

    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json=payload,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_invalid_student_uuid(client, payload, endpoint):
    payload["student_id"] = "invalid-uuid"

    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json=payload,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_missing_features(client, payload, endpoint):
    del payload["features"]

    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json=payload,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_extra_request_fields(client, payload, endpoint):
    payload["unexpected_field"] = True

    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json=payload,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_inactive_model(
    client,
    payload,
    providers,
    db_session,
    endpoint,
):
    provider = getattr(providers, endpoint)

    repository = MLModelRepository(db_session)

    model = repository.get_or_register(
        provider.metadata,
    )

    model.is_active = False

    db_session.commit()

    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json=payload,
    )

    assert response.status_code == 503
    assert response.json()["code"] == "ML_MODEL_INACTIVE"


@pytest.mark.parametrize(
    ("environment", "provider_mode", "error_code"),
    [
        ("testing", "real", "ML_PROVIDER_UNAVAILABLE"),
        ("production", "mock", "MOCK_PROVIDER_DISABLED"),
    ],
)
def test_unavailable_provider(
    client,
    application,
    payload,
    environment,
    provider_mode,
    error_code,
):
    def unavailable_registry():
        return create_provider_registry(
            Settings(
                environment=environment,
                ml_provider=provider_mode,
            ),
        )

    application.dependency_overrides[get_provider_registry] = unavailable_registry

    response = client.post(
        f"{BASE_URL}/academic",
        json=payload,
    )

    assert response.status_code == 503
    assert response.json()["code"] == error_code


def test_repeated_predictions_create_history(
    client,
    payload,
):
    first = client.post(
        f"{BASE_URL}/academic",
        json=payload,
    )

    second = client.post(
        f"{BASE_URL}/academic",
        json=payload,
    )

    assert first.status_code == 201
    assert second.status_code == 201

    first_data = first.json()
    second_data = second.json()

    assert first_data["id"] != second_data["id"]
    assert first_data["model"]["id"] == second_data["model"]["id"]
    assert first_data["result"] == second_data["result"]


def test_prediction_routes_in_openapi(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    for endpoint in ("academic", "dropout"):
        operation = paths[f"{BASE_URL}/{endpoint}"]["post"]

        assert "201" in operation["responses"]
        assert "400" in operation["responses"]
        assert "404" in operation["responses"]
        assert "422" in operation["responses"]
        assert "503" in operation["responses"]


def test_prediction_failure_returns_safe_error(
    application,
    payload,
    providers,
    monkeypatch,
):
    def failing_prediction(features):
        raise RuntimeError("Internal inference failure")

    monkeypatch.setattr(
        providers.academic,
        "predict",
        failing_prediction,
    )

    with TestClient(
        application,
        raise_server_exceptions=False,
    ) as client:
        response = client.post(
            f"{BASE_URL}/academic",
            json=payload,
        )

    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_SERVER_ERROR"
    assert "Internal inference failure" not in response.text


def create_stored_prediction(
    client,
    payload,
    endpoint="academic",
):
    response = client.post(
        f"{BASE_URL}/{endpoint}",
        json=payload,
    )

    assert response.status_code == 201

    return response.json()


def history_url(student):
    return f"/api/v1/students/{student['id']}/predictions"


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_retrieve_prediction(
    client,
    payload,
    endpoint,
):
    created = create_stored_prediction(
        client,
        payload,
        endpoint,
    )

    response = client.get(
        f"{BASE_URL}/{created['id']}",
    )

    assert response.status_code == 200
    assert response.json() == created


def test_retrieve_missing_prediction(client):
    response = client.get(
        f"{BASE_URL}/{uuid4()}",
    )

    assert response.status_code == 404
    assert response.json()["code"] == "PREDICTION_NOT_FOUND"


def test_retrieve_invalid_prediction_uuid(client):
    response = client.get(
        f"{BASE_URL}/invalid-uuid",
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_student_prediction_history(
    client,
    student,
    payload,
):
    academic = create_stored_prediction(
        client,
        payload,
        "academic",
    )

    dropout = create_stored_prediction(
        client,
        payload,
        "dropout",
    )

    response = client.get(history_url(student))

    assert response.status_code == 200

    data = response.json()

    assert data["pagination"]["total_items"] == 2

    assert {item["id"] for item in data["items"]} == {
        academic["id"],
        dropout["id"],
    }


def test_empty_student_prediction_history(
    client,
    student,
):
    response = client.get(history_url(student))

    assert response.status_code == 200

    data = response.json()

    assert data["items"] == []
    assert data["pagination"]["total_items"] == 0
    assert data["pagination"]["total_pages"] == 0


def test_missing_student_prediction_history(client):
    response = client.get(
        f"/api/v1/students/{uuid4()}/predictions",
    )

    assert response.status_code == 404
    assert response.json()["code"] == "STUDENT_NOT_FOUND"


def test_prediction_history_pagination(
    client,
    student,
    payload,
):
    for _ in range(5):
        create_stored_prediction(client, payload)

    all_ids = set()

    for page, expected_count in (
        (1, 2),
        (2, 2),
        (3, 1),
        (4, 0),
    ):
        response = client.get(
            history_url(student),
            params={
                "page": page,
                "page_size": 2,
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert len(data["items"]) == expected_count
        assert data["pagination"]["page"] == page
        assert data["pagination"]["total_items"] == 5
        assert data["pagination"]["total_pages"] == 3

        all_ids.update(item["id"] for item in data["items"])

    assert len(all_ids) == 5


@pytest.mark.parametrize(
    "model_type",
    ["academic", "dropout", "clustering"],
)
def test_prediction_history_model_filter(
    client,
    student,
    payload,
    model_type,
):
    create_stored_prediction(
        client,
        payload,
        "academic",
    )

    create_stored_prediction(
        client,
        payload,
        "dropout",
    )

    response = client.get(
        history_url(student),
        params={"model_type": model_type},
    )

    assert response.status_code == 200

    data = response.json()

    expected_count = 0 if model_type == "clustering" else 1

    assert len(data["items"]) == expected_count
    assert data["pagination"]["total_items"] == expected_count

    assert all(item["model"]["model_type"] == model_type for item in data["items"])


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
        {"model_type": "unknown"},
    ],
)
def test_invalid_history_query_parameters(
    client,
    student,
    params,
):
    response = client.get(
        history_url(student),
        params=params,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_prediction_history_is_student_specific(
    client,
    student,
    payload,
):
    first = create_stored_prediction(
        client,
        payload,
    )

    response = client.post(
        "/api/v1/students",
        json={
            "student_code": f"TEST-{uuid4().hex}",
        },
    )

    assert response.status_code == 201

    another_student = response.json()

    create_stored_prediction(
        client,
        {
            "student_id": another_student["id"],
            "features": FEATURES,
        },
    )

    response = client.get(history_url(student))

    assert response.status_code == 200

    data = response.json()

    assert data["pagination"]["total_items"] == 1
    assert data["items"][0]["id"] == first["id"]


def test_history_available_for_inactive_student(
    client,
    student,
    payload,
):
    created = create_stored_prediction(
        client,
        payload,
    )

    response = client.delete(
        f"/api/v1/students/{student['id']}",
    )

    assert response.status_code == 204

    response = client.get(history_url(student))

    assert response.status_code == 200
    assert response.json()["items"][0]["id"] == created["id"]

    response = client.get(
        f"{BASE_URL}/{created['id']}",
    )

    assert response.status_code == 200


def test_history_available_for_inactive_model(
    client,
    student,
    payload,
    db_session,
):
    from uuid import UUID

    created = create_stored_prediction(
        client,
        payload,
    )

    repository = MLModelRepository(db_session)

    model = repository.get_by_id(
        UUID(created["model"]["id"]),
    )

    assert model is not None

    model.is_active = False
    db_session.commit()

    response = client.get(
        f"{BASE_URL}/{created['id']}",
    )

    assert response.status_code == 200

    response = client.get(history_url(student))

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 1


def test_retrieval_independent_of_provider_availability(
    client,
    application,
    student,
    payload,
):
    created = create_stored_prediction(
        client,
        payload,
    )

    def unavailable_registry():
        return create_provider_registry(
            Settings(
                environment="testing",
                ml_provider="real",
            ),
        )

    application.dependency_overrides[get_provider_registry] = unavailable_registry

    response = client.post(
        f"{BASE_URL}/academic",
        json=payload,
    )

    assert response.status_code == 503

    response = client.get(
        f"{BASE_URL}/{created['id']}",
    )

    assert response.status_code == 200

    response = client.get(history_url(student))

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 1


def test_retrieval_does_not_execute_inference(
    client,
    student,
    payload,
    providers,
    monkeypatch,
):
    created = create_stored_prediction(
        client,
        payload,
    )

    def unexpected_inference(features):
        pytest.fail("Retrieval must not execute inference")

    monkeypatch.setattr(
        providers.academic,
        "predict",
        unexpected_inference,
    )

    response = client.get(
        f"{BASE_URL}/{created['id']}",
    )

    assert response.status_code == 200

    response = client.get(history_url(student))

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 1


def test_prediction_history_newest_first(
    client,
    student,
    payload,
    db_session,
):
    from datetime import UTC, datetime, timedelta
    from uuid import UUID

    first = create_stored_prediction(client, payload)
    second = create_stored_prediction(client, payload)

    repository = PredictionRepository(db_session)

    older = repository.get_by_id(UUID(first["id"]))
    newer = repository.get_by_id(UUID(second["id"]))

    assert older is not None
    assert newer is not None

    now = datetime.now(UTC)

    older.created_at = now - timedelta(days=1)
    newer.created_at = now

    db_session.commit()

    response = client.get(history_url(student))

    assert response.status_code == 200

    assert [item["id"] for item in response.json()["items"]] == [second["id"], first["id"]]


def test_prediction_query_routes_in_openapi(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    for path in (
        "/api/v1/predictions/{prediction_id}",
        "/api/v1/students/{student_id}/predictions",
    ):
        assert "get" in paths[path]
        assert "200" in paths[path]["get"]["responses"]
        assert "404" in paths[path]["get"]["responses"]


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
def test_retrieve_prediction_explanation(
    client,
    payload,
    endpoint,
):
    from app.schemas.prediction import (
        PredictionExplanationResponse,
    )

    created = create_stored_prediction(
        client,
        payload,
        endpoint,
    )

    response = client.get(
        f"{BASE_URL}/{created['id']}/explanation",
    )

    assert response.status_code == 200

    data = PredictionExplanationResponse.model_validate(
        response.json(),
    )

    assert str(data.prediction_id) == created["id"]
    assert data.is_mock is True
    assert data.explanation.method == "mock"
    assert data.explanation.output_space == "probability"
    assert len(data.explanation.features) == 3


@pytest.mark.parametrize(
    ("endpoint", "output_label"),
    [
        ("academic", "predicted_pass_rate"),
        ("dropout", "dropout_probability"),
    ],
)
def test_explanation_reconstructs_prediction(
    client,
    payload,
    endpoint,
    output_label,
):
    created = create_stored_prediction(
        client,
        payload,
        endpoint,
    )

    response = client.get(
        f"{BASE_URL}/{created['id']}/explanation",
    )

    assert response.status_code == 200

    explanation = response.json()["explanation"]

    assert explanation["output_label"] == output_label

    reconstructed = explanation["base_value"] + sum(
        feature["contribution"] for feature in explanation["features"]
    )

    assert reconstructed == pytest.approx(
        created["result"][output_label],
        abs=1e-6,
    )


def test_explanation_matches_stored_record(
    client,
    payload,
    db_session,
):
    from uuid import UUID

    created = create_stored_prediction(
        client,
        payload,
    )

    repository = PredictionRepository(db_session)

    stored = repository.get_by_id(
        UUID(created["id"]),
    )

    assert stored is not None
    assert stored.explanation is not None

    response = client.get(
        f"{BASE_URL}/{created['id']}/explanation",
    )

    assert response.status_code == 200
    assert response.json()["explanation"] == stored.explanation


def test_explanation_for_missing_prediction(client):
    response = client.get(
        f"{BASE_URL}/{uuid4()}/explanation",
    )

    assert response.status_code == 404
    assert response.json()["code"] == "PREDICTION_NOT_FOUND"


def test_explanation_invalid_prediction_uuid(client):
    response = client.get(
        f"{BASE_URL}/invalid-uuid/explanation",
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_prediction_without_explanation(
    client,
    payload,
    providers,
    db_session,
):
    from uuid import UUID

    models = MLModelRepository(db_session)
    predictions = PredictionRepository(db_session)

    model = models.get_or_register(
        providers.academic.metadata,
    )

    prediction = predictions.create(
        student_id=UUID(payload["student_id"]),
        model_id=model.id,
        input_features=payload["features"],
        result={
            "risk_level": "medium",
            "predicted_pass_rate": 0.65,
        },
        explanation=None,
    )

    db_session.commit()

    response = client.get(
        f"{BASE_URL}/{prediction.id}/explanation",
    )

    assert response.status_code == 404
    assert response.json()["code"] == "EXPLANATION_NOT_FOUND"

    response = client.get(
        f"{BASE_URL}/{prediction.id}",
    )

    assert response.status_code == 200
    assert response.json()["explanation_available"] is False


def test_explanation_available_without_provider(
    client,
    application,
    payload,
):
    created = create_stored_prediction(
        client,
        payload,
    )

    def unavailable_registry():
        return create_provider_registry(
            Settings(
                environment="testing",
                ml_provider="real",
            ),
        )

    application.dependency_overrides[get_provider_registry] = unavailable_registry

    response = client.get(
        f"{BASE_URL}/{created['id']}/explanation",
    )

    assert response.status_code == 200
    assert response.json()["is_mock"] is True


def test_explanation_does_not_execute_inference(
    client,
    payload,
    providers,
    monkeypatch,
):
    created = create_stored_prediction(
        client,
        payload,
    )

    def unexpected_inference(features):
        pytest.fail(
            "Explanation retrieval must not execute inference",
        )

    monkeypatch.setattr(
        providers.academic,
        "predict",
        unexpected_inference,
    )

    response = client.get(
        f"{BASE_URL}/{created['id']}/explanation",
    )

    assert response.status_code == 200


def test_explanation_available_for_inactive_student(
    client,
    student,
    payload,
):
    created = create_stored_prediction(
        client,
        payload,
    )

    response = client.delete(
        f"/api/v1/students/{student['id']}",
    )

    assert response.status_code == 204

    response = client.get(
        f"{BASE_URL}/{created['id']}/explanation",
    )

    assert response.status_code == 200


def test_explanation_available_for_inactive_model(
    client,
    payload,
    db_session,
):
    from uuid import UUID

    created = create_stored_prediction(
        client,
        payload,
    )

    repository = MLModelRepository(db_session)

    model = repository.get_by_id(
        UUID(created["model"]["id"]),
    )

    assert model is not None

    model.is_active = False
    db_session.commit()

    response = client.get(
        f"{BASE_URL}/{created['id']}/explanation",
    )

    assert response.status_code == 200


def test_explanation_route_in_openapi(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200

    path = "/api/v1/predictions/{prediction_id}/explanation"

    operation = response.json()["paths"][path]["get"]

    assert "200" in operation["responses"]
    assert "404" in operation["responses"]
    assert "422" in operation["responses"]


@pytest.mark.parametrize(
    "endpoint",
    ["academic", "dropout"],
)
@pytest.mark.parametrize(
    "invalid_features",
    [
        '{"grade": NaN}',
        '{"grade": Infinity}',
        '{"grade": -Infinity}',
        '{"grade": 1e999}',
        '{"nested": {"grade": NaN}}',
        '{"grades": [10, Infinity]}',
    ],
)
def test_non_finite_prediction_features(
    client,
    student,
    db_session,
    endpoint,
    invalid_features,
):
    body = '{"student_id": "' + student["id"] + '", "features": ' + invalid_features + "}"

    response = client.post(
        f"{BASE_URL}/{endpoint}",
        content=body,
        headers={
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"

    from uuid import UUID

    repository = PredictionRepository(db_session)

    assert (
        repository.count_by_student(
            UUID(student["id"]),
        )
        == 0
    )


def test_complete_prediction_lifecycle(
    client,
    student,
    payload,
    providers,
    db_session,
):
    from uuid import UUID

    from app.schemas.prediction import PredictionRequest
    from app.services.prediction import PredictionService

    student_id = student["id"]

    response = client.post(
        f"/api/v1/students/{student_id}/academic-records",
        json={
            "academic_year": 1,
            "semester": 1,
            "metrics": FEATURES,
        },
    )

    assert response.status_code == 201

    academic = create_stored_prediction(
        client,
        payload,
        "academic",
    )

    dropout = create_stored_prediction(
        client,
        payload,
        "dropout",
    )

    service = PredictionService(
        session=db_session,
        providers=providers,
    )

    clustering = service.predict_clustering(
        PredictionRequest.model_validate(payload),
    )

    response = client.get(history_url(student))

    assert response.status_code == 200

    history = response.json()

    assert history["pagination"]["total_items"] == 3

    assert {item["model"]["model_type"] for item in history["items"]} == {
        "academic",
        "dropout",
        "clustering",
    }

    for prediction_id in (
        academic["id"],
        dropout["id"],
        str(clustering.id),
    ):
        response = client.get(
            f"{BASE_URL}/{prediction_id}",
        )

        assert response.status_code == 200
        assert response.json()["model"]["is_mock"] is True

    for prediction in (academic, dropout):
        response = client.get(
            f"{BASE_URL}/{prediction['id']}/explanation",
        )

        assert response.status_code == 200
        assert response.json()["explanation"]["method"] == "mock"

    response = client.get(
        f"{BASE_URL}/{clustering.id}/explanation",
    )

    assert response.status_code == 404
    assert response.json()["code"] == "EXPLANATION_NOT_FOUND"

    response = client.delete(
        f"/api/v1/students/{student_id}",
    )

    assert response.status_code == 204

    for endpoint in ("academic", "dropout"):
        response = client.post(
            f"{BASE_URL}/{endpoint}",
            json=payload,
        )

        assert response.status_code == 400
        assert response.json()["code"] == "STUDENT_INACTIVE"

    response = client.get(history_url(student))

    assert response.status_code == 200
    assert response.json()["pagination"]["total_items"] == 3

    response = client.get(
        f"{BASE_URL}/{academic['id']}/explanation",
    )

    assert response.status_code == 200

    repository = PredictionRepository(db_session)

    assert (
        repository.count_by_student(
            UUID(student_id),
        )
        == 3
    )
