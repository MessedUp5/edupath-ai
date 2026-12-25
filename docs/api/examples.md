# EduPath AI - API Examples

All examples contain synthetic data.
These endpoints are planned contracts unless otherwise stated.

## 1. Create Student

POST /api/v1/students

Request:

    {
      "student_code": "STU-001",
      "first_name": "Demo",
      "last_name": "Student",
      "email": "student@example.com",
      "programme": "Computer Science"
    }

Response - 201 Created:

    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "student_code": "STU-001",
      "first_name": "Demo",
      "last_name": "Student",
      "email": "student@example.com",
      "programme": "Computer Science",
      "is_active": true,
      "created_at": "2026-12-25T10:00:00Z",
      "updated_at": "2026-12-25T10:00:00Z"
    }

## 2. List Students

GET /api/v1/students?page=1&page_size=20

Response - 200 OK:

    {
      "items": [
        {
          "id": "550e8400-e29b-41d4-a716-446655440000",
          "student_code": "STU-001",
          "first_name": "Demo",
          "last_name": "Student",
          "email": "student@example.com",
          "programme": "Computer Science",
          "is_active": true,
          "created_at": "2026-12-25T10:00:00Z",
          "updated_at": "2026-12-25T10:00:00Z"
        }
      ],
      "pagination": {
        "page": 1,
        "page_size": 20,
        "total_items": 1,
        "total_pages": 1
      }
    }

## 3. Update Student

PATCH /api/v1/students/550e8400-e29b-41d4-a716-446655440000

Request:

    {
      "programme": "Software Engineering"
    }

Returns the updated StudentResponse.

## 4. Create Academic Record

POST /api/v1/students/550e8400-e29b-41d4-a716-446655440000/academic-records

Request:

    {
      "academic_year": 1,
      "semester": 1,
      "metrics": {
        "curricular_units_enrolled": 6,
        "curricular_units_approved": 4,
        "curricular_units_evaluations": 8,
        "curricular_units_grade": 13.5
      }
    }

Response - 201 Created:

    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "student_id": "550e8400-e29b-41d4-a716-446655440000",
      "academic_year": 1,
      "semester": 1,
      "metrics": {
        "curricular_units_enrolled": 6,
        "curricular_units_approved": 4,
        "curricular_units_evaluations": 8,
        "curricular_units_grade": 13.5
      },
      "created_at": "2026-12-25T10:05:00Z",
      "updated_at": "2026-12-25T10:05:00Z"
    }

## 5. Academic Prediction

POST /api/v1/predictions/academic

Request:

    {
      "student_id": "550e8400-e29b-41d4-a716-446655440000",
      "features": {
        "curricular_units_enrolled": 6,
        "curricular_units_approved": 4,
        "curricular_units_grade": 13.5
      }
    }

Response - 201 Created:

    {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "student_id": "550e8400-e29b-41d4-a716-446655440000",
      "model": {
        "id": "550e8400-e29b-41d4-a716-446655440010",
        "name": "Academic Performance Mock",
        "model_type": "academic",
        "version": "0.1.0",
        "is_mock": true
      },
      "input_features": {
        "curricular_units_enrolled": 6,
        "curricular_units_approved": 4,
        "curricular_units_grade": 13.5
      },
      "result": {
        "risk_level": "medium",
        "predicted_pass_rate": 0.65
      },
      "explanation_available": false,
      "created_at": "2026-12-25T10:10:00Z"
    }

## 6. Dropout Prediction

POST /api/v1/predictions/dropout

Request:

    {
      "student_id": "550e8400-e29b-41d4-a716-446655440000",
      "features": {
        "curricular_units_approved": 4,
        "curricular_units_grade": 13.5,
        "tuition_fees_up_to_date": false
      }
    }

Response - 201 Created:

    {
      "id": "550e8400-e29b-41d4-a716-446655440003",
      "student_id": "550e8400-e29b-41d4-a716-446655440000",
      "model": {
        "id": "550e8400-e29b-41d4-a716-446655440011",
        "name": "Dropout Risk Mock",
        "model_type": "dropout",
        "version": "0.1.0",
        "is_mock": true
      },
      "input_features": {
        "curricular_units_approved": 4,
        "curricular_units_grade": 13.5,
        "tuition_fees_up_to_date": false
      },
      "result": {
        "risk_level": "high",
        "dropout_probability": 0.82,
        "predicted_class": "dropout"
      },
      "explanation_available": true,
      "created_at": "2026-12-25T10:15:00Z"
    }

## 7. Prediction Explanation

GET /api/v1/predictions/550e8400-e29b-41d4-a716-446655440003/explanation

Response - 200 OK:

    {
      "prediction_id": "550e8400-e29b-41d4-a716-446655440003",
      "is_mock": true,
      "explanation": {
        "method": "mock",
        "output_label": "dropout",
        "output_space": "probability",
        "base_value": 0.5,
        "features": [
          {
            "feature": "curricular_units_approved",
            "value": 4,
            "contribution": 0.12
          },
          {
            "feature": "curricular_units_grade",
            "value": 13.5,
            "contribution": -0.05
          },
          {
            "feature": "tuition_fees_up_to_date",
            "value": false,
            "contribution": 0.25
          }
        ]
      }
    }

## 8. Dashboard Summary

GET /api/v1/dashboard/summary

Response - 200 OK:

    {
      "students": {
        "total_students": 200,
        "active_students": 185,
        "inactive_students": 15
      },
      "predictions": {
        "total_predictions": 340,
        "academic_predictions": 170,
        "dropout_predictions": 150,
        "clustering_predictions": 20
      },
      "academic_risk": {
        "low": 90,
        "medium": 55,
        "high": 25,
        "unassessed": 15
      },
      "dropout_risk": {
        "low": 80,
        "medium": 48,
        "high": 32,
        "unassessed": 25
      },
      "recent_predictions": [],
      "includes_mock_predictions": true,
      "generated_at": "2026-12-25T10:20:00Z"
    }

## 9. Cluster Distribution

GET /api/v1/clusters

Response - 200 OK:

    {
      "model": {
        "id": "550e8400-e29b-41d4-a716-446655440012",
        "name": "Student Clustering Mock",
        "model_type": "clustering",
        "version": "0.1.0",
        "is_mock": true
      },
      "total_students": 200,
      "clusters": [
        {
          "cluster_id": 0,
          "label": "Strong performance",
          "description": "Illustrative student group",
          "student_count": 90,
          "characteristics": {
            "average_grade": 15.5
          }
        },
        {
          "cluster_id": 1,
          "label": "Moderate performance",
          "description": "Illustrative student group",
          "student_count": 70,
          "characteristics": {
            "average_grade": 12.5
          }
        },
        {
          "cluster_id": 2,
          "label": "Needs support",
          "description": "Illustrative student group",
          "student_count": 40,
          "characteristics": {
            "average_grade": 8.5
          }
        }
      ],
      "generated_at": "2026-12-25T10:25:00Z"
    }

## 10. Standard Error

Response - 404 Not Found:

    {
      "code": "STUDENT_NOT_FOUND",
      "message": "The requested student was not found.",
      "details": []
    }

This is the planned standard error format.
