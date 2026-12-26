import argparse
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class SmokeTester:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.passed = 0
        self.failed = 0

    def request(
        self,
        path: str,
        method: str = "GET",
        headers: dict[str, str] | None = None,
    ):
        request = Request(
            f"{self.base_url}{path}",
            method=method,
            headers=headers or {},
        )

        try:
            with urlopen(request, timeout=10) as response:
                return (
                    response.status,
                    response.headers,
                    response.read(),
                )
        except HTTPError as error:
            return (
                error.code,
                error.headers,
                error.read(),
            )

    def check(
        self,
        name: str,
        condition: bool,
    ) -> None:
        if condition:
            self.passed += 1
            print(f"[PASS] {name}")
        else:
            self.failed += 1
            print(f"[FAIL] {name}")

    def get_json(
        self,
        path: str,
        expected_status: int = 200,
    ) -> dict:
        status, _, body = self.request(path)

        self.check(
            f"GET {path} -> {expected_status}",
            status == expected_status,
        )

        if status != expected_status:
            raise RuntimeError(f"Unexpected HTTP status: {status}")

        return json.loads(body)

    def run(self) -> int:
        health = self.get_json("/api/v1/health")

        self.check(
            "Application is healthy",
            health["status"] == "ok",
        )

        readiness = self.get_json("/api/v1/ready")

        self.check(
            "Database is connected",
            readiness["database"] == "connected",
        )

        students = self.get_json(
            "/api/v1/students?page=1&page_size=5",
        )

        self.check(
            "Student pagination returns five items",
            len(students["items"]) == 5,
        )

        self.check(
            "Student pagination metadata is correct",
            students["pagination"]["page"] == 1 and students["pagination"]["page_size"] == 5,
        )

        self.check(
            "Student dataset is populated",
            students["pagination"]["total_items"] >= 100,
        )

        student_id = students["items"][0]["id"]

        student = self.get_json(
            f"/api/v1/students/{student_id}",
        )

        self.check(
            "Student detail matches requested ID",
            student["id"] == student_id,
        )

        records = self.get_json(
            f"/api/v1/students/{student_id}/academic-records",
        )

        self.check(
            "Student has academic history",
            len(records) >= 2,
        )

        predictions = self.get_json(
            f"/api/v1/students/{student_id}/predictions",
        )

        self.check(
            "Student has prediction history",
            len(predictions["items"]) >= 3,
        )

        model_types = {prediction["model"]["model_type"] for prediction in predictions["items"]}

        self.check(
            "All three prediction types are available",
            {"academic", "dropout", "clustering"} <= model_types,
        )

        academic = next(
            prediction
            for prediction in predictions["items"]
            if prediction["model"]["model_type"] == "academic"
        )

        prediction_id = academic["id"]

        prediction = self.get_json(
            f"/api/v1/predictions/{prediction_id}",
        )

        self.check(
            "Prediction detail matches requested ID",
            prediction["id"] == prediction_id,
        )

        explanation = self.get_json(
            f"/api/v1/predictions/{prediction_id}/explanation",
        )

        self.check(
            "Prediction explanation is available",
            explanation["prediction_id"] == prediction_id,
        )

        self.check(
            "Explanation is marked as simulated",
            explanation["is_mock"] is True and explanation["explanation"]["method"] == "mock",
        )

        dashboard = self.get_json(
            "/api/v1/dashboard/summary",
        )

        self.check(
            "Dashboard includes student statistics",
            dashboard["students"]["total_students"] >= 100,
        )

        self.check(
            "Dashboard includes prediction statistics",
            dashboard["predictions"]["total_predictions"] >= 300,
        )

        self.check(
            "Dashboard identifies mock predictions",
            dashboard["includes_mock_predictions"] is True,
        )

        for risk_type in ("academic_risk", "dropout_risk"):
            distribution = dashboard[risk_type]

            self.check(
                f"{risk_type} distribution is consistent",
                sum(distribution.values()) == dashboard["students"]["active_students"],
            )

        clusters = self.get_json("/api/v1/clusters")

        self.check(
            "Three mock clusters are available",
            len(clusters["clusters"]) == 3,
        )

        self.check(
            "Cluster distribution totals are consistent",
            sum(cluster["student_count"] for cluster in clusters["clusters"])
            == clusters["total_students"],
        )

        for cluster in clusters["clusters"]:
            cluster_id = cluster["cluster_id"]

            members = self.get_json(
                f"/api/v1/clusters/{cluster_id}/students?page=1&page_size=5",
            )

            self.check(
                f"Cluster {cluster_id} membership is consistent",
                members["pagination"]["total_items"] == cluster["student_count"],
            )

        validation = self.get_json(
            "/api/v1/students?page=0",
            expected_status=422,
        )

        self.check(
            "Validation error uses standard contract",
            validation["code"] == "VALIDATION_ERROR",
        )

        missing = self.get_json(
            "/api/v1/students/00000000-0000-0000-0000-000000000000",
            expected_status=404,
        )

        self.check(
            "Missing student uses standard error contract",
            missing["code"] == "STUDENT_NOT_FOUND",
        )

        status, headers, _ = self.request(
            "/api/v1/students",
            method="OPTIONS",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

        self.check(
            "Frontend CORS preflight succeeds",
            status == 200,
        )

        self.check(
            "Frontend origin is allowed",
            headers.get("Access-Control-Allow-Origin") == "http://localhost:5173",
        )

        self.check(
            "Frontend POST requests are allowed",
            "POST"
            in headers.get(
                "Access-Control-Allow-Methods",
                "",
            ),
        )

        openapi = self.get_json("/openapi.json")

        http_methods = {
            "get",
            "post",
            "put",
            "patch",
            "delete",
            "options",
            "head",
            "trace",
        }

        operations = sum(
            method in http_methods for path in openapi["paths"].values() for method in path
        )

        self.check(
            "OpenAPI exposes all 18 public operations",
            operations == 18,
        )

        status, _, _ = self.request("/docs")

        self.check(
            "Swagger UI is available",
            status == 200,
        )

        print()
        print("=== Smoke Test Summary ===")
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")

        return 0 if self.failed == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify a running EduPath AI demo backend.",
    )

    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8001",
    )

    args = parser.parse_args()

    tester = SmokeTester(args.base_url)

    try:
        return tester.run()
    except Exception as error:
        print(f"[ERROR] Smoke test interrupted: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
