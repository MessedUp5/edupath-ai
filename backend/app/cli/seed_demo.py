import argparse
import json
import logging
from dataclasses import asdict

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.demo.academic_records import DEFAULT_SEMESTER_COUNT
from app.demo.seeding import DemoSeeder
from app.demo.students import (
    DEFAULT_RANDOM_SEED,
    DEFAULT_STUDENT_COUNT,
)
from app.ml.registry import create_provider_registry

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Populate EduPath AI with synthetic demo data.",
    )

    parser.add_argument(
        "--count",
        type=int,
        default=DEFAULT_STUDENT_COUNT,
        help="Number of synthetic student profiles.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_RANDOM_SEED,
        help="Random seed for reproducible generation.",
    )

    parser.add_argument(
        "--semesters",
        type=int,
        default=DEFAULT_SEMESTER_COUNT,
        help="Number of academic semesters per student.",
    )

    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    try:
        settings = get_settings()

        if settings.environment != "development":
            logger.error("Demo seeding is restricted to development.")
            return 1

        if settings.ml_provider != "mock":
            logger.error("Demo seeding requires ML_PROVIDER=mock.")
            return 1

        providers = create_provider_registry(settings)

        logger.info(
            "Seeding database %s with %d synthetic students.",
            settings.postgres_db,
            args.count,
        )

        with SessionLocal() as session:
            seeder = DemoSeeder(
                session=session,
                providers=providers,
            )

            summary = seeder.seed(
                count=args.count,
                seed=args.seed,
                semester_count=args.semesters,
            )

        print(
            json.dumps(
                asdict(summary),
                indent=2,
            ),
        )

        logger.info("Demo seeding completed.")

        return 0

    except Exception:
        logger.exception("Demo seeding failed.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
