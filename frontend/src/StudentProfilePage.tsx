
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import axios from 'axios'
import {
  ArrowLeft,
  GraduationCap,
  Mail,
  BookOpen,
  AlertTriangle,
  Activity,
  RefreshCw,
  Plus,
  Pencil,
  X,
} from 'lucide-react'

const API_URL = 'http://localhost:8001/api/v1'

interface Student {
  id: string
  student_code: string
  first_name: string | null
  last_name: string | null
  email: string | null
  programme: string | null
  is_active: boolean
}

interface AcademicMetrics {
  curricular_units_grade?: number
  curricular_units_approved?: number
  curricular_units_enrolled?: number
  curricular_units_evaluations?: number
  curricular_units_without_evaluations?: number
}

interface AcademicRecord {
  id: string
  academic_year: number
  semester: number
  metrics: AcademicMetrics
}

interface AcademicRecordForm {
  academic_year: string
  semester: string
  curricular_units_enrolled: string
  curricular_units_approved: string
  curricular_units_grade: string
  curricular_units_evaluations: string
  curricular_units_without_evaluations: string
}

interface Prediction {
  id: string
  model: {
    name: string
    model_type: string
    version: string
    is_mock: boolean
  }
  result: {
    risk_level?: string
    predicted_pass_rate?: number
    dropout_probability?: number
    predicted_class?: string
    label?: string
    cluster_id?: number
    description?: string
  }
  explanation_available: boolean
  created_at: string
}

interface Explanation {
  prediction_id: string
  is_mock: boolean
  explanation: {
    method: string
    output_label: string
    base_value: number
    features: {
      feature: string
      value: number
      contribution: number
    }[]
  }
}

const emptyForm: AcademicRecordForm = {
  academic_year: '',
  semester: '',
  curricular_units_enrolled: '',
  curricular_units_approved: '',
  curricular_units_grade: '',
  curricular_units_evaluations: '',
  curricular_units_without_evaluations: '',
}

function StudentProfilePage() {
  const { studentId } = useParams()
  const navigate = useNavigate()

  const [student, setStudent] = useState<Student | null>(null)
  const [records, setRecords] = useState<AcademicRecord[]>([])
  const [predictions, setPredictions] = useState<Prediction[]>([])
  const [explanation, setExplanation] = useState<Explanation | null>(null)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  const [showRecordModal, setShowRecordModal] = useState(false)
  const [editingRecordId, setEditingRecordId] = useState<string | null>(null)
  const [recordForm, setRecordForm] = useState<AcademicRecordForm>(emptyForm)
  const [savingRecord, setSavingRecord] = useState(false)
  const [recordError, setRecordError] = useState('')

  useEffect(() => {
    const fetchProfile = async () => {
      if (!studentId) return

      try {
        setLoading(true)
        setError('')
        setExplanation(null)

        const [studentResponse, recordsResponse, predictionsResponse] =
          await Promise.all([
            axios.get<Student>(`${API_URL}/students/${studentId}`),
            axios.get<AcademicRecord[]>(
              `${API_URL}/students/${studentId}/academic-records`,
            ),
            axios.get<{ items: Prediction[] }>(
              `${API_URL}/students/${studentId}/predictions`,
            ),
          ])

        setStudent(studentResponse.data)
        setRecords(recordsResponse.data)
        setPredictions(predictionsResponse.data.items)

        const academicPrediction = predictionsResponse.data.items.find(
          (prediction) => prediction.model.model_type === 'academic',
        )

        if (academicPrediction?.explanation_available) {
          try {
            const explanationResponse = await axios.get<Explanation>(
              `${API_URL}/predictions/${academicPrediction.id}/explanation`,
            )
            setExplanation(explanationResponse.data)
          } catch {
            setExplanation(null)
          }
        }
      } catch {
        setError('Unable to load this student profile. Please try again.')
      } finally {
        setLoading(false)
      }
    }

    fetchProfile()
  }, [studentId, refreshKey])

  const openCreateRecord = () => {
    setEditingRecordId(null)
    setRecordForm(emptyForm)
    setRecordError('')
    setShowRecordModal(true)
  }

  const openEditRecord = (record: AcademicRecord) => {
    setEditingRecordId(record.id)
    setRecordForm({
      academic_year: String(record.academic_year),
      semester: String(record.semester),
      curricular_units_enrolled: String(
        record.metrics.curricular_units_enrolled ?? '',
      ),
      curricular_units_approved: String(
        record.metrics.curricular_units_approved ?? '',
      ),
      curricular_units_grade: String(
        record.metrics.curricular_units_grade ?? '',
      ),
      curricular_units_evaluations: String(
        record.metrics.curricular_units_evaluations ?? '',
      ),
      curricular_units_without_evaluations: String(
        record.metrics.curricular_units_without_evaluations ?? '',
      ),
    })
    setRecordError('')
    setShowRecordModal(true)
  }

  const closeRecordModal = () => {
    if (savingRecord) return
    setShowRecordModal(false)
    setRecordError('')
  }

  const handleRecordFormChange = (
    field: keyof AcademicRecordForm,
    value: string,
  ) => {
    setRecordForm((previous) => ({
      ...previous,
      [field]: value,
    }))
  }

  const handleRecordSubmit = async (
    event: React.FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault()

    if (!studentId) return

    const requiredFields = [
      recordForm.academic_year,
      recordForm.semester,
      recordForm.curricular_units_enrolled,
      recordForm.curricular_units_approved,
      recordForm.curricular_units_grade,
      recordForm.curricular_units_evaluations,
      recordForm.curricular_units_without_evaluations,
    ]

    if (requiredFields.some((value) => value.trim() === '')) {
      setRecordError('Please complete all academic record fields.')
      return
    }

    const year = Number(recordForm.academic_year)
    const semester = Number(recordForm.semester)
    const enrolled = Number(recordForm.curricular_units_enrolled)
    const approved = Number(recordForm.curricular_units_approved)
    const grade = Number(recordForm.curricular_units_grade)
    const evaluations = Number(recordForm.curricular_units_evaluations)
    const withoutEvaluations = Number(
      recordForm.curricular_units_without_evaluations,
    )

    const numericValues = [
      year,
      semester,
      enrolled,
      approved,
      grade,
      evaluations,
      withoutEvaluations,
    ]

    if (numericValues.some((value) => !Number.isFinite(value))) {
      setRecordError('Please enter valid numeric values.')
      return
    }

    if (
      !Number.isInteger(year) ||
      year < 1 ||
      !Number.isInteger(semester) ||
      semester < 1
    ) {
      setRecordError(
        'Academic year and semester must be whole numbers of at least 1.',
      )
      return
    }

    if (
      !Number.isInteger(enrolled) ||
      !Number.isInteger(approved) ||
      !Number.isInteger(evaluations) ||
      !Number.isInteger(withoutEvaluations) ||
      enrolled < 0 ||
      approved < 0 ||
      evaluations < 0 ||
      withoutEvaluations < 0 ||
      approved > enrolled ||
      withoutEvaluations > enrolled
    ) {
      setRecordError(
        'Please check the unit and evaluation values. Approved units and units without evaluations cannot exceed enrolled units.',
      )
      return
    }

    if (grade < 0) {
      setRecordError('Average grade cannot be negative.')
      return
    }

    const payload = {
      academic_year: year,
      semester,
      metrics: {
        curricular_units_enrolled: enrolled,
        curricular_units_approved: approved,
        curricular_units_grade: grade,
        curricular_units_evaluations: evaluations,
        curricular_units_without_evaluations: withoutEvaluations,
      },
    }

    try {
      setSavingRecord(true)
      setRecordError('')

      if (editingRecordId) {
        await axios.patch(
          `${API_URL}/academic-records/${editingRecordId}`,
          payload,
        )
      } else {
        await axios.post(
          `${API_URL}/students/${studentId}/academic-records`,
          payload,
        )
      }

      setShowRecordModal(false)
      setRecordForm(emptyForm)
      setEditingRecordId(null)
      setRefreshKey((previous) => previous + 1)
    } catch (err) {
      if (axios.isAxiosError(err)) {
        const message =
          err.response?.data?.message ??
          err.response?.data?.detail

        if (err.response?.status === 409) {
          setRecordError(
            'An academic record already exists for this academic year and semester.',
          )
        } else {
          setRecordError(
            typeof message === 'string'
              ? message
              : 'Unable to save the academic record. Please try again.',
          )
        }
      } else {
        setRecordError('An unexpected error occurred. Please try again.')
      }
    } finally {
      setSavingRecord(false)
    }
  }

  if (loading) {
    return <div className="profile-message">Loading student profile...</div>
  }

  if (error || !student) {
    return (
      <div className="profile-message error-message">
        {error || 'Student not found.'}
        <button onClick={() => navigate('/students')}>Back to Students</button>
      </div>
    )
  }

  const academicPrediction = predictions.find(
    (prediction) => prediction.model.model_type === 'academic',
  )

  const dropoutPrediction = predictions.find(
    (prediction) => prediction.model.model_type === 'dropout',
  )

  const clusterPrediction = predictions.find(
    (prediction) => prediction.model.model_type === 'clustering',
  )

  const formatPercent = (value?: number) =>
    value === undefined ? 'N/A' : `${(value * 100).toFixed(2)}%`

  const featureNames: Record<string, string> = {
    curricular_units_enrolled: 'Units enrolled',
    curricular_units_evaluations: 'Evaluations',
    curricular_units_without_evaluations: 'Units without evaluations',
    curricular_units_grade: 'Average grade',
    curricular_units_approved: 'Units approved',
  }

  return (
    <div className="student-profile-page">
      <button
        className="profile-back-button"
        onClick={() => navigate('/students')}
      >
        <ArrowLeft size={17} /> Back to Students
      </button>

      <section className="welcome-section">
        <div>
          <div className="eyebrow">
            <span className="live-dot" /> STUDENT PROFILE
          </div>
          <h1>
            {[student.first_name, student.last_name]
              .filter(Boolean)
              .join(' ') || 'Unnamed Student'}
          </h1>
          <p>
            {student.student_code} · {student.programme ?? 'Programme not provided'}
          </p>
        </div>

        <span className={`risk-pill ${student.is_active ? 'low' : 'high'}`}>
          {student.is_active ? 'Active' : 'Inactive'}
        </span>
      </section>

      <div className="demo-notice">
        <AlertTriangle size={17} />
        <span>
          Synthetic demonstration student. All predictions and explanations
          shown here are generated by mock models, not trained ML models.
        </span>
      </div>

      <section className="panel profile-details">
        <div className="profile-section-heading">
          <GraduationCap size={20} />
          <h2>Student Information</h2>
        </div>

        <div className="profile-info-grid">
          <div>
            <span>Student ID</span>
            <strong>{student.student_code}</strong>
          </div>
          <div>
            <span>Programme</span>
            <strong>{student.programme ?? 'Not provided'}</strong>
          </div>
          <div>
            <span>Email Address</span>
            <strong>
              <Mail size={14} /> {student.email ?? 'Not provided'}
            </strong>
          </div>
          <div>
            <span>Account Status</span>
            <strong>{student.is_active ? 'Active' : 'Inactive'}</strong>
          </div>
        </div>
      </section>

      <section className="profile-predictions">
        <div className="profile-section-heading">
          <Activity size={20} />
          <h2>Prediction Overview</h2>
        </div>

        <div className="profile-metrics-grid">
          <div className="panel profile-metric">
            <span>Predicted Pass Rate</span>
            <strong>
              {formatPercent(academicPrediction?.result.predicted_pass_rate)}
            </strong>
            <span className="risk-pill high">
              {academicPrediction?.result.risk_level ?? 'Unavailable'} risk
            </span>
          </div>

          <div className="panel profile-metric">
            <span>Dropout Probability</span>
            <strong>
              {formatPercent(dropoutPrediction?.result.dropout_probability)}
            </strong>
            <span className="risk-pill medium">
              {dropoutPrediction?.result.risk_level ?? 'Unavailable'} risk
            </span>
          </div>

          <div className="panel profile-metric">
            <span>Student Cluster</span>
            <strong>
              {clusterPrediction?.result.cluster_id !== undefined
                ? `Cluster ${clusterPrediction.result.cluster_id}`
                : 'N/A'}
            </strong>
            <span>
              {clusterPrediction?.result.label ?? 'No cluster available'}
            </span>
          </div>
        </div>
      </section>

      <section className="panel profile-records">
        <div className="profile-records-heading">
          <div className="profile-section-heading">
            <BookOpen size={20} />
            <h2>Academic Records</h2>
          </div>

          <button
            className="student-primary-button"
            onClick={openCreateRecord}
            disabled={!student.is_active}
          >
            <Plus size={16} /> Add Academic Record
          </button>
        </div>

        {!student.is_active && (
          <p className="record-info-message">
            Academic records cannot be added to an inactive student.
          </p>
        )}

        {records.length === 0 ? (
          <p>No academic records available.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>YEAR</th>
                  <th>SEMESTER</th>
                  <th>UNITS ENROLLED</th>
                  <th>UNITS APPROVED</th>
                  <th>AVERAGE GRADE</th>
                  <th>EVALUATIONS</th>
                  <th>WITHOUT EVALUATIONS</th>
                  <th>ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td>Year {record.academic_year}</td>
                    <td>{record.semester}</td>
                    <td>{record.metrics.curricular_units_enrolled ?? '—'}</td>
                    <td>{record.metrics.curricular_units_approved ?? '—'}</td>
                    <td>{record.metrics.curricular_units_grade ?? '—'}</td>
                    <td>{record.metrics.curricular_units_evaluations ?? '—'}</td>
                    <td>
                      {record.metrics.curricular_units_without_evaluations ?? '—'}
                    </td>
                    <td>
                      <button
                        className="student-icon-button"
                        title="Edit academic record"
                        aria-label="Edit academic record"
                        onClick={() => openEditRecord(record)}
                      >
                        <Pencil size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel profile-explanation">
        <div className="profile-section-heading">
          <Activity size={20} />
          <h2>Prediction Explanation</h2>
        </div>

        {explanation ? (
          <>
            <div className="demo-notice">
              <AlertTriangle size={16} />
              <span>
                Simulated feature contributions from a mock explanation method.
                These are not genuine SHAP values.
              </span>
            </div>

            {explanation.explanation.features.map((feature) => (
              <div className="feature-row" key={feature.feature}>
                <div className="feature-label">
                  <strong>
                    {featureNames[feature.feature] ?? feature.feature}
                  </strong>
                  <span>
                    Value: {feature.value} · Contribution:{' '}
                    {feature.contribution.toFixed(4)}
                  </span>
                </div>

                <div className="contribution-track">
                  <div
                    className={`contribution-bar ${
                      feature.contribution >= 0 ? 'positive' : 'negative'
                    }`}
                    style={{
                      width: `${Math.min(
                        Math.abs(feature.contribution) / 0.5 * 100,
                        100,
                      )}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </>
        ) : (
          <p>No prediction explanation is available.</p>
        )}
      </section>

      <section className="panel profile-history">
        <div className="profile-section-heading">
          <RefreshCw size={20} />
          <h2>Prediction History</h2>
        </div>

        {predictions.length === 0 ? (
          <p>No prediction history available.</p>
        ) : (
          predictions.map((prediction) => (
            <div className="history-item" key={prediction.id}>
              <div>
                <strong>{prediction.model.name}</strong>
                <span>
                  {new Date(prediction.created_at).toLocaleString()}
                </span>
              </div>
              <span className="risk-pill medium">
                {prediction.model.is_mock ? 'Mock model' : 'Trained model'}
              </span>
            </div>
          ))
        )}
      </section>

      {showRecordModal && (
        <div className="student-modal-overlay">
          <div className="student-modal academic-record-modal">
            <div className="student-modal-heading">
              <div>
                <h2>
                  {editingRecordId
                    ? 'Edit Academic Record'
                    : 'Add Academic Record'}
                </h2>
                <p>
                  Enter the student's academic performance information.
                </p>
              </div>

              <button
                className="student-modal-close"
                onClick={closeRecordModal}
                disabled={savingRecord}
                aria-label="Close form"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleRecordSubmit}>
              <div className="student-form-grid">
                <label>
                  Academic Year *
                  <input
                    type="number"
                    min="1"
                    step="1"
                    required
                    value={recordForm.academic_year}
                    onChange={(event) =>
                      handleRecordFormChange('academic_year', event.target.value)
                    }
                    placeholder="e.g. 2"
                  />
                </label>

                <label>
                  Semester *
                  <input
                    type="number"
                    min="1"
                    step="1"
                    required
                    value={recordForm.semester}
                    onChange={(event) =>
                      handleRecordFormChange('semester', event.target.value)
                    }
                    placeholder="e.g. 1"
                  />
                </label>

                <label>
                  Units Enrolled *
                  <input
                    type="number"
                    min="0"
                    step="1"
                    required
                    value={recordForm.curricular_units_enrolled}
                    onChange={(event) =>
                      handleRecordFormChange(
                        'curricular_units_enrolled',
                        event.target.value,
                      )
                    }
                    placeholder="e.g. 6"
                  />
                </label>

                <label>
                  Units Approved *
                  <input
                    type="number"
                    min="0"
                    step="1"
                    required
                    value={recordForm.curricular_units_approved}
                    onChange={(event) =>
                      handleRecordFormChange(
                        'curricular_units_approved',
                        event.target.value,
                      )
                    }
                    placeholder="e.g. 4"
                  />
                </label>

                <label>
                  Average Grade *
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    required
                    value={recordForm.curricular_units_grade}
                    onChange={(event) =>
                      handleRecordFormChange(
                        'curricular_units_grade',
                        event.target.value,
                      )
                    }
                    placeholder="e.g. 13.5"
                  />
                </label>

                <label>
                  Evaluations *
                  <input
                    type="number"
                    min="0"
                    step="1"
                    required
                    value={recordForm.curricular_units_evaluations}
                    onChange={(event) =>
                      handleRecordFormChange(
                        'curricular_units_evaluations',
                        event.target.value,
                      )
                    }
                    placeholder="e.g. 7"
                  />
                </label>

                <label className="student-form-full">
                  Units Without Evaluations *
                  <input
                    type="number"
                    min="0"
                    step="1"
                    required
                    value={recordForm.curricular_units_without_evaluations}
                    onChange={(event) =>
                      handleRecordFormChange(
                        'curricular_units_without_evaluations',
                        event.target.value,
                      )
                    }
                    placeholder="e.g. 1"
                  />
                </label>
              </div>

              {recordError && (
                <p className="student-form-error">{recordError}</p>
              )}

              <div className="student-modal-actions">
                <button
                  type="button"
                  className="student-secondary-button"
                  onClick={closeRecordModal}
                  disabled={savingRecord}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="student-primary-button"
                  disabled={savingRecord}
                >
                  {savingRecord
                    ? 'Saving...'
                    : editingRecordId
                      ? 'Save Changes'
                      : 'Create Record'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <footer className="footer">
        EduPath AI <span>•</span> Student Profile <span>•</span> Demo interface
      </footer>
    </div>
  )
}

export default StudentProfilePage
