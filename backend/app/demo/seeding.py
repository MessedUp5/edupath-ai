from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.demo.academic_records import (
    DEFAULT_SEMESTER_COUNT,
    generate_academic_records,
)
from app.demo.features import build_demo_features
from app.demo.students import (
    DEFAULT_RANDOM_SEED,
    DEFAULT_STUDENT_COUNT,
    generate_students,
)
from app.ml.registry import ProviderRegistry
from app.models.prediction import Prediction
from app.repositories.academic_record import AcademicRecordRepository
from app.repositories.ml_model import MLModelRepository
from app.repositories.student import StudentRepository
from app.schemas.academic_record import AcademicRecordCreate
from app.schemas.prediction import PredictionRequest
from app.services.model_initialization import ModelInitializationService
from app.services.prediction import PredictionService


@dataclass(slots=True)
class SeedSummary:
    students_created: int = 0
    students_reused: int = 0
    students_skipped: int = 0
    academic_records_created: int = 0
    academic_records_reused: int = 0
    predictions_created: int = 0
    predictions_reused: int = 0
    models_initialized: int = 0


class DemoSeeder:
    def __init__(
        self,
        session: Session,
        providers: ProviderRegistry,
    ) -> None:
        configured_providers = (
            providers.academic,
            providers.dropout,
            providers.clustering,
        )

        if not all(provider.metadata.is_mock for provider in configured_providers):
            raise ValueError("Demo seeding requires mock providers.")

        self.session = session
        self.providers = providers
        self.students = StudentRepository(session)
        self.records = AcademicRecordRepository(session)
        self.models = MLModelRepository(session)

        self.predictions = PredictionService(
            session=session,
            providers=providers,
        )

        self.initializer = ModelInitializationService(
            session=session,
            providers=providers,
        )

    def seed(
        self,
        count: int = DEFAULT_STUDENT_COUNT,
        seed: int = DEFAULT_RANDOM_SEED,
        semester_count: int = DEFAULT_SEMESTER_COUNT,
    ) -> SeedSummary:
        profiles = generate_students(
            count=count,
            seed=seed,
        )

        # Validate semester configuration before writing.
        generate_academic_records(
            profiles[0].student_code,
            seed=seed,
            semester_count=semester_count,
        )

        summary = SeedSummary()

        try:
            models = self.initializer.initialize_models()

            summary.models_initialized = len(models)

            for profile in profiles:
                student = self.students.get_by_code(
                    profile.student_code,
                )

                if student is None:
                    student = self.students.create(profile)
                    self.session.commit()

                    summary.students_created += 1

                else:
                    # Avoid modifying unrelated records
                    # that happen to share a demo code.
                    if student.email != profile.email:
                        summary.students_skipped += 1
                        continue

                    if not student.is_active:
                        summary.students_skipped += 1
                        continue

                    summary.students_reused += 1

                generated_records = generate_academic_records(
                    student.student_code,
                    seed=seed,
                    semester_count=semester_count,
                )

                for record in generated_records:
                    existing = self.records.get_by_period(
                        student.id,
                        record.academic_year,
                        record.semester,
                    )

                    if existing is not None:
                        summary.academic_records_reused += 1
                        continue

                    self.records.create(
                        student.id,
                        record,
                    )

                    summary.academic_records_created += 1

                self.session.commit()

                stored_records = [
                    AcademicRecordCreate(
                        academic_year=record.academic_year,
                        semester=record.semester,
                        metrics=record.metrics,
                    )
                    for record in self.records.list_by_student(
                        student.id,
                    )
                ]

                request = PredictionRequest(
                    student_id=student.id,
                    features=build_demo_features(
                        stored_records,
                    ),
                )

                operations = (
                    (
                        self.providers.academic,
                        self.predictions.predict_academic,
                    ),
                    (
                        self.providers.dropout,
                        self.predictions.predict_dropout,
                    ),
                    (
                        self.providers.clustering,
                        self.predictions.predict_clustering,
                    ),
                )

                for provider, predict in operations:
                    metadata = provider.metadata

                    model = self.models.get_by_name_and_version(
                        metadata.name,
                        metadata.version,
                    )

                    if model is None:
                        raise RuntimeError("Initialized model could not be found.")

                    existing_id = self.session.scalar(
                        select(Prediction.id)
                        .where(
                            Prediction.student_id == student.id,
                            Prediction.model_id == model.id,
                            Prediction.input_features == request.features,
                        )
                        .limit(1),
                    )

                    if existing_id is not None:
                        summary.predictions_reused += 1
                        continue

                    predict(request)

                    summary.predictions_created += 1

            self.session.commit()

            return summary

        except Exception:
            self.session.rollback()
            raise
