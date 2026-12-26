import { useEffect, useMemo, useState } from 'react'
import axios from 'axios'
import { useNavigate } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  Search,
  RefreshCw,
  TrendingUp,
  GraduationCap,
  ShieldAlert,
} from 'lucide-react'

const API_URL = 'http://localhost:8001/api/v1'

interface Student {
  id: string
  student_code: string
  first_name: string
  last_name: string
  programme: string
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

interface StudentPrediction {
  student: Student
  predictions: Prediction[]
}

interface StudentResponse {
  items: Student[]
  pagination: {
    page: number
    page_size: number
    total_items: number
    total_pages: number
  }
}

interface PredictionResponse {
  items: Prediction[]
}

function PredictionsPage() {
  const navigate = useNavigate()
  const [records, setRecords] = useState<StudentPrediction[]>([])
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [totalStudents, setTotalStudents] = useState(0)
  const [search, setSearch] = useState('')
  const [riskFilter, setRiskFilter] = useState('all')
  const [typeFilter, setTypeFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    const fetchPredictions = async () => {
      try {
        setLoading(true)
        setError('')

        const studentResponse = await axios.get<StudentResponse>(
          `${API_URL}/students`,
          {
            params: {
              page,
              page_size: 10,
            },
          },
        )

        const students = studentResponse.data.items

        const predictionResults = await Promise.all(
          students.map(async (student) => {
            try {
              const response = await axios.get<PredictionResponse>(
                `${API_URL}/students/${student.id}/predictions`,
              )

              return {
                student,
                predictions: response.data.items,
              }
            } catch {
              return {
                student,
                predictions: [],
              }
            }
          }),
        )

        setRecords(predictionResults)
        setTotalPages(studentResponse.data.pagination.total_pages)
        setTotalStudents(studentResponse.data.pagination.total_items)
      } catch {
        setError(
          'Unable to load predictions. Please check that the backend is running.',
        )
      } finally {
        setLoading(false)
      }
    }

    fetchPredictions()
  }, [page, refreshKey])

  const allPredictions = records.flatMap((record) =>
    record.predictions.map((prediction) => ({
      ...prediction,
      student: record.student,
    })),
  )

  const filteredPredictions = useMemo(() => {
    return allPredictions.filter((prediction) => {
      const searchText = search.toLowerCase()

      const matchesSearch =
        prediction.student.student_code.toLowerCase().includes(searchText) ||
        `${prediction.student.first_name} ${prediction.student.last_name}`
          .toLowerCase()
          .includes(searchText) ||
        prediction.model.name.toLowerCase().includes(searchText)

      const risk = prediction.result.risk_level?.toLowerCase() ?? 'unknown'

      const matchesRisk =
        riskFilter === 'all' || risk === riskFilter

      const matchesType =
        typeFilter === 'all' ||
        prediction.model.model_type === typeFilter

      return matchesSearch && matchesRisk && matchesType
    })
  }, [allPredictions, search, riskFilter, typeFilter])

  const academicCount = allPredictions.filter(
    (item) => item.model.model_type === 'academic',
  ).length

  const dropoutCount = allPredictions.filter(
    (item) => item.model.model_type === 'dropout',
  ).length

  const highRiskCount = allPredictions.filter(
    (item) => item.result.risk_level?.toLowerCase() === 'high',
  ).length

  const formatPercent = (value?: number) =>
    value === undefined ? '—' : `${(value * 100).toFixed(2)}%`

  const getPredictionValue = (prediction: Prediction) => {
    if (prediction.model.model_type === 'academic') {
      return formatPercent(prediction.result.predicted_pass_rate)
    }

    if (prediction.model.model_type === 'dropout') {
      return formatPercent(prediction.result.dropout_probability)
    }

    return prediction.result.label ?? 'Cluster assigned'
  }

  const getPredictionLabel = (prediction: Prediction) => {
    if (prediction.model.model_type === 'academic') {
      return 'Predicted pass rate'
    }

    if (prediction.model.model_type === 'dropout') {
      return 'Dropout probability'
    }

    return 'Cluster classification'
  }

  const getRiskClass = (risk?: string) => {
    const value = risk?.toLowerCase()

    if (value === 'high') return 'high'
    if (value === 'medium') return 'medium'
    if (value === 'low') return 'low'

    return 'unknown'
  }

  return (
    <div className="predictions-page">
      <section className="welcome-section">
        <div>
          <div className="eyebrow">
            <span className="live-dot" /> ANALYTICS & EARLY WARNING
          </div>
          <h1>Predictions</h1>
          <p>
            Monitor academic performance, dropout risk and student clusters.
          </p>
        </div>

        <button
          className="prediction-refresh"
          onClick={() => setRefreshKey((current) => current + 1)}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </section>

      <div className="prediction-demo-notice">
        <AlertTriangle size={18} />
        <div>
          <strong>Demonstration predictions</strong>
          <p>
            These results are generated by backend mock models. They are not
            predictions from trained machine learning models.
          </p>
        </div>
      </div>

      <section className="prediction-stats">
        <div className="panel prediction-stat-card">
          <div className="prediction-stat-icon blue">
            <Activity size={21} />
          </div>
          <div>
            <span>Predictions loaded</span>
            <strong>{loading ? '—' : allPredictions.length}</strong>
            <small>Across the current student page</small>
          </div>
        </div>

        <div className="panel prediction-stat-card">
          <div className="prediction-stat-icon purple">
            <GraduationCap size={21} />
          </div>
          <div>
            <span>Academic predictions</span>
            <strong>{loading ? '—' : academicCount}</strong>
            <small>Pass-rate estimates</small>
          </div>
        </div>

        <div className="panel prediction-stat-card">
          <div className="prediction-stat-icon orange">
            <ShieldAlert size={21} />
          </div>
          <div>
            <span>Dropout predictions</span>
            <strong>{loading ? '—' : dropoutCount}</strong>
            <small>Dropout probability estimates</small>
          </div>
        </div>

        <div className="panel prediction-stat-card">
          <div className="prediction-stat-icon red">
            <TrendingUp size={21} />
          </div>
          <div>
            <span>High-risk results</span>
            <strong>{loading ? '—' : highRiskCount}</strong>
            <small>Across the current student page</small>
          </div>
        </div>
      </section>

      <section className="panel predictions-table-panel">
        <div className="panel-heading">
          <div>
            <h2>Student Predictions</h2>
            <p>
              {totalStudents} students in the directory · Page {page} of {totalPages}
            </p>
          </div>
        </div>

        <div className="prediction-filters">
          <div className="search-box">
            <Search size={17} />
            <input
              placeholder="Search student or model..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          <select
            value={typeFilter}
            onChange={(event) => setTypeFilter(event.target.value)}
          >
            <option value="all">All prediction types</option>
            <option value="academic">Academic</option>
            <option value="dropout">Dropout</option>
            <option value="clustering">Clustering</option>
          </select>

          <select
            value={riskFilter}
            onChange={(event) => setRiskFilter(event.target.value)}
          >
            <option value="all">All risk levels</option>
            <option value="high">High risk</option>
            <option value="medium">Medium risk</option>
            <option value="low">Low risk</option>
          </select>
        </div>

        {loading ? (
          <div className="prediction-message">Loading predictions...</div>
        ) : error ? (
          <div className="prediction-message error-message">{error}</div>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>STUDENT</th>
                    <th>PREDICTION TYPE</th>
                    <th>RESULT</th>
                    <th>RISK LEVEL</th>
                    <th>MODEL</th>
                    <th>STATUS</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredPredictions.map((prediction) => (
                    <tr
                    key={prediction.id}
                    className="clickable-student-row"
                    onClick={() =>
                        navigate(`/students/${prediction.student.id}`)
                    }
                    >
                      <td>
                        <div className="prediction-student">
                          <div className="student-avatar">
                            {prediction.student.first_name[0]}
                            {prediction.student.last_name[0]}
                          </div>
                          <div>
                            <strong>
                              {prediction.student.first_name}{' '}
                              {prediction.student.last_name}
                            </strong>
                            <span>{prediction.student.student_code}</span>
                          </div>
                        </div>
                      </td>

                      <td className="prediction-type">
                        {prediction.model.model_type}
                      </td>

                      <td>
                        <div className="prediction-result">
                          <strong>{getPredictionValue(prediction)}</strong>
                          <span>{getPredictionLabel(prediction)}</span>
                        </div>
                      </td>

                      <td>
                        {prediction.result.risk_level ? (
                          <span
                            className={`risk-pill ${getRiskClass(
                              prediction.result.risk_level,
                            )}`}
                          >
                            {prediction.result.risk_level}
                          </span>
                        ) : (
                          <span className="prediction-no-risk">Not applicable</span>
                        )}
                      </td>

                      <td className="muted-cell">
                        {prediction.model.name}
                      </td>

                      <td>
                        <span className="prediction-model-status">
                          {prediction.model.is_mock ? 'Mock' : 'Trained'}
                        </span>
                      </td>
                    </tr>
                  ))}

                  {filteredPredictions.length === 0 && (
                    <tr>
                      <td colSpan={6} className="prediction-empty">
                        No matching predictions found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <div className="students-pagination">
              <span>Page {page} of {totalPages}</span>

              <div>
                <button
                  className="row-action"
                  disabled={page === 1}
                  onClick={() => setPage((current) => current - 1)}
                  aria-label="Previous page"
                >
                  ‹
                </button>

                <button
                  className="row-action"
                  disabled={page === totalPages}
                  onClick={() => setPage((current) => current + 1)}
                  aria-label="Next page"
                >
                  ›
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      <footer className="footer">
        EduPath AI <span>•</span> Predictions <span>•</span> Demo interface
      </footer>
    </div>
  )
}

export default PredictionsPage
