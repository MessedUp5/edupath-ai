from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.prediction import Prediction
from app.models.student import Student


class ClusteringRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _latest_assignments(self, model_id: UUID):
        ranked = (
            select(
                Prediction.student_id.label("student_id"),
                Prediction.result["cluster_id"].astext.label("cluster_id"),
                func.row_number()
                .over(
                    partition_by=Prediction.student_id,
                    order_by=(
                        Prediction.created_at.desc(),
                        Prediction.id.desc(),
                    ),
                )
                .label("row_number"),
            )
            .join(
                Student,
                Prediction.student_id == Student.id,
            )
            .where(
                Prediction.model_id == model_id,
                Student.is_active.is_(True),
            )
            .subquery()
        )

        return (
            select(
                ranked.c.student_id,
                ranked.c.cluster_id,
            )
            .where(
                ranked.c.row_number == 1,
            )
            .subquery()
        )

    def get_cluster_counts(
        self,
        model_id: UUID,
    ) -> dict[int, int]:
        assignments = self._latest_assignments(model_id)

        statement = (
            select(
                assignments.c.cluster_id,
                func.count(assignments.c.student_id),
            )
            .where(
                assignments.c.cluster_id.op("~")(
                    r"^(0|[1-9][0-9]*)$",
                ),
            )
            .group_by(assignments.c.cluster_id)
        )

        return {
            int(cluster_id): count for cluster_id, count in self.session.execute(statement).all()
        }

    def list_cluster_students(
        self,
        model_id: UUID,
        cluster_id: int,
        offset: int = 0,
        limit: int = 20,
    ) -> list[Student]:
        assignments = self._latest_assignments(model_id)

        statement = (
            select(Student)
            .join(
                assignments,
                Student.id == assignments.c.student_id,
            )
            .where(
                assignments.c.cluster_id == str(cluster_id),
            )
            .order_by(
                Student.created_at.desc(),
                Student.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )

        return list(
            self.session.scalars(statement).all(),
        )

    def count_cluster_students(
        self,
        model_id: UUID,
        cluster_id: int,
    ) -> int:
        assignments = self._latest_assignments(model_id)

        statement = select(func.count(assignments.c.student_id)).where(
            assignments.c.cluster_id == str(cluster_id),
        )

        return self.session.execute(
            statement,
        ).scalar_one()
