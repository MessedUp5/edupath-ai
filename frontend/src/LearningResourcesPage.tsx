
import { useEffect, useMemo, useState } from 'react'
import axios from 'axios'
import {
  BookOpen,
  Clock,
  GraduationCap,
  Lightbulb,
  Search,
  Target,
  UserRound,
  AlertTriangle,
} from 'lucide-react'

const API_URL = 'http://localhost:8001/api/v1'

interface Student {
  id: string
  student_code: string
  first_name: string
  last_name: string
  programme: string
}

interface StudentResponse {
  items: Student[]
}

interface AcademicRecord {
  id: string
  academic_year: number
  semester: number
  metrics: {
    curricular_units_grade: number
    curricular_units_approved: number
    curricular_units_enrolled: number
    curricular_units_evaluations: number
    curricular_units_without_evaluations: number
  }
}

interface Prediction {
  id: string
  model: {
    model_type: string
    is_mock: boolean
  }
  result: {
    risk_level?: string
    predicted_pass_rate?: number
    dropout_probability?: number
  }
  created_at: string
}

interface PredictionResponse {
  items: Prediction[]
}

interface Resource {
  id: number
  title: string
  category: string
  description: string
  level: string
  duration: string
  reason: string
  type: string
}

const resources: Resource[] = [
  {
    id: 1,
    title: 'Introduction to Programming',
    category: 'Programming',
    description:
      'Build a foundation in programming concepts, variables, conditions and loops.',
    level: 'Beginner',
    duration: '3 hours',
    reason: 'Useful for strengthening foundational technical knowledge.',
    type: 'Course',
  },
  {
    id: 2,
    title: 'Understanding Database Fundamentals',
    category: 'Database Systems',
    description:
      'Learn relational databases, SQL queries and basic database design.',
    level: 'Beginner',
    duration: '2 hours',
    reason: 'Supports improvement in core information systems concepts.',
    type: 'Learning module',
  },
  {
    id: 3,
    title: 'Problem Solving with Mathematics',
    category: 'Mathematics',
    description:
      'Practise logical reasoning, mathematical foundations and problem-solving.',
    level: 'Intermediate',
    duration: '4 hours',
    reason:
      'Provides additional practice for students who need academic support.',
    type: 'Practice',
  },
  {
    id: 4,
    title: 'Effective Study Strategies',
    category: 'Study Skills',
    description:
      'Explore time management, active recall and structured revision techniques.',
    level: 'Beginner',
    duration: '1 hour',
    reason:
      'Can help students organise their learning and study routines.',
    type: 'Guide',
  },
  {
    id: 5,
    title: 'Academic Writing Essentials',
    category: 'Communication',
    description:
      'Improve academic writing, referencing and assignment preparation.',
    level: 'Beginner',
    duration: '2 hours',
    reason: 'Helps strengthen communication and coursework skills.',
    type: 'Guide',
  },
  {
    id: 6,
    title: 'Introduction to Data Analysis',
    category: 'Data Analytics',
    description:
      'Understand datasets, descriptive statistics and basic data interpretation.',
    level: 'Intermediate',
    duration: '3 hours',
    reason: 'Builds analytical skills for information systems coursework.',
    type: 'Course',
  },
]

function LearningResourcesPage() {
  const [students, setStudents] = useState<Student[]>([])
  const [selectedStudentId, setSelectedStudentId] = useState('')
  const [studentSearch, setStudentSearch] = useState('')
  const [records, setRecords] = useState<AcademicRecord[]>([])
  const [predictions, setPredictions] = useState<Prediction[]>([])
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All')
  const [loadingStudents, setLoadingStudents] = useState(true)
  const [loadingDetails, setLoadingDetails] = useState(false)
  const [error, setError] = useState('')

  const filteredStudents = students.filter((student) => {
    const query = studentSearch.toLowerCase().trim()

    return (
      student.student_code.toLowerCase().includes(query) ||
      `${student.first_name} ${student.last_name}`
        .toLowerCase()
        .includes(query)
    )
  })

  useEffect(() => {
    const fetchStudents = async () => {
      try {
        setLoadingStudents(true)
        setError('')

        const response = await axios.get<StudentResponse>(
          `${API_URL}/students`,
          { params: { page: 1, page_size: 100 } },
        )

        setStudents(response.data.items)

        if (response.data.items.length > 0) {
          setSelectedStudentId(response.data.items[0].id)
        }
      } catch {
        setError(
          'Unable to load students. Please check that the backend is running.',
        )
      } finally {
        setLoadingStudents(false)
      }
    }

    fetchStudents()
  }, [])

  useEffect(() => {
    if (!selectedStudentId) return

    const fetchStudentDetails = async () => {
      try {
        setLoadingDetails(true)
        setError('')
        setRecords([])
        setPredictions([])

        const [recordsResponse, predictionsResponse] = await Promise.all([
          axios.get<AcademicRecord[]>(
            `${API_URL}/students/${selectedStudentId}/academic-records`,
          ),
          axios.get<PredictionResponse>(
            `${API_URL}/students/${selectedStudentId}/predictions`,
          ),
        ])

        setRecords(recordsResponse.data)
        setPredictions(predictionsResponse.data.items)
      } catch {
        setError(
          'Unable to load this student’s academic information.',
        )
      } finally {
        setLoadingDetails(false)
      }
    }

    fetchStudentDetails()
  }, [selectedStudentId])

  const selectedStudent = students.find(
    (student) => student.id === selectedStudentId,
  )

  const latestRecord = useMemo(() => {
    return [...records].sort((a, b) => {
      if (a.academic_year !== b.academic_year) {
        return b.academic_year - a.academic_year
      }

      return b.semester - a.semester
    })[0]
  }, [records])

  const academicPrediction = predictions.find(
    (prediction) => prediction.model.model_type === 'academic',
  )

  const dropoutPrediction = predictions.find(
    (prediction) => prediction.model.model_type === 'dropout',
  )

  const metrics = latestRecord?.metrics

  const approvalRatio =
    metrics && metrics.curricular_units_enrolled > 0
      ? metrics.curricular_units_approved /
        metrics.curricular_units_enrolled
      : null

  const recommendationReasons: Record<number, string> = {}

  if (metrics) {
    if (metrics.curricular_units_grade < 10) {
      recommendationReasons[3] =
        'The latest recorded average grade is below 10 out of 20. Additional foundational practice may help.'

      recommendationReasons[4] =
        'Structured revision and active recall may help strengthen academic preparation.'
    }

    if (approvalRatio !== null && approvalRatio < 0.5) {
      recommendationReasons[4] =
        'Fewer than half of the enrolled curricular units were approved in the latest record. Structured study planning may help.'
    }

    if (metrics.curricular_units_without_evaluations > 0) {
      recommendationReasons[4] =
        'The latest record includes curricular units without evaluations. A structured study routine may help students keep up with assessments.'
    }

    if (
      metrics.curricular_units_approved === 0 &&
      metrics.curricular_units_enrolled > 0
    ) {
      recommendationReasons[3] =
        'No curricular units were approved in the latest record. Foundational practice may be a useful starting point.'
    }
  }

  if (
    academicPrediction?.result.risk_level === 'high' ||
    dropoutPrediction?.result.risk_level === 'high'
  ) {
    recommendationReasons[4] =
      'A mock prediction indicates high risk. Study planning and regular revision may provide useful support.'
  }

  if (
    academicPrediction?.result.risk_level === 'medium' ||
    dropoutPrediction?.result.risk_level === 'medium'
  ) {
    if (!recommendationReasons[4]) {
      recommendationReasons[4] =
        'A mock prediction indicates medium risk. Strengthening study routines may help maintain academic progress.'
    }
  }

  const recommendedIds = Object.keys(recommendationReasons).map(Number)

  const categories = [
    'All',
    ...Array.from(new Set(resources.map((resource) => resource.category))),
  ]

  const filteredResources = resources.filter((resource) => {
    const matchesSearch =
      resource.title.toLowerCase().includes(search.toLowerCase()) ||
      resource.description.toLowerCase().includes(search.toLowerCase())

    const matchesCategory =
      category === 'All' || resource.category === category

    return matchesSearch && matchesCategory
  })

  return (
    <div className="resources-page">
      {/* Page heading */}
      <section className="welcome-section">
        <div>
          <div className="eyebrow">
            <span className="live-dot" />
            LEARNING SUPPORT
          </div>

          <h1>Learning Resources</h1>

          <p>
            Explore learning materials selected using student academic
            information and transparent support rules.
          </p>
        </div>
      </section>

      {/* Demo notice */}
      <div className="demo-notice">
        <Lightbulb size={18} />

        <span>
          Recommendations use rule-based guidance from synthetic academic
          records and mock predictions. They are not generated by trained
          recommendation or machine learning models.
        </span>
      </div>

      {/* Student selector */}
      <section className="panel student-resource-selector">
        <div className="panel-heading">
          <div>
            <h2>Select a student</h2>
            <p>
              View learning suggestions based on their latest academic record.
            </p>
          </div>

          <UserRound size={23} />
        </div>

        {loadingStudents ? (
          <p className="students-message">Loading students...</p>
        ) : error && students.length === 0 ? (
          <p className="students-message error-message">{error}</p>
        ) : (
          <div className="student-search-wrapper">
            <div className="student-search-box">
              <Search size={19} />

              <input
                type="text"
                placeholder="Search by student name or ID..."
                value={studentSearch}
                onChange={(event) =>
                  setStudentSearch(event.target.value)
                }
              />

              {studentSearch && (
                <button
                  type="button"
                  onClick={() => setStudentSearch('')}
                  aria-label="Clear student search"
                >
                  ×
                </button>
              )}
            </div>

            {studentSearch.trim() && (
              <div className="student-search-results">
                {filteredStudents.length > 0 ? (
                  filteredStudents.slice(0, 8).map((student) => (
                    <button
                      type="button"
                      key={student.id}
                      className={`student-search-result ${
                        selectedStudentId === student.id ? 'selected' : ''
                      }`}
                      onClick={() => {
                        setSelectedStudentId(student.id)
                        setStudentSearch('')
                      }}
                    >
                      <span>
                        <strong>
                          {student.first_name} {student.last_name}
                        </strong>

                        <small>
                          {student.student_code} · {student.programme}
                        </small>
                      </span>

                      {selectedStudentId === student.id && (
                        <span>✓</span>
                      )}
                    </button>
                  ))
                ) : (
                  <p className="students-message">
                    No matching students found.
                  </p>
                )}
              </div>
            )}
          </div>
        )}

        {/* Selected student identity */}
        {selectedStudent && !loadingDetails && (
          <div className="selected-student-info">
            <div className="student-avatar">
              <UserRound size={22} />
            </div>

            <div className="student-identity">
              <strong>
                {selectedStudent.first_name} {selectedStudent.last_name}
              </strong>

              <span>{selectedStudent.student_code}</span>
            </div>

            <div className="student-programme">
              <span>PROGRAMME</span>
              <strong>{selectedStudent.programme}</strong>
            </div>

            <span className="student-selected-label">
              Selected student
            </span>
          </div>
        )}

        {loadingDetails && (
          <p className="students-message">
            Loading academic information...
          </p>
        )}

        {error && students.length > 0 && (
          <p className="students-message error-message">{error}</p>
        )}
      </section>

      {/* Student academic overview */}
      {!loadingDetails && selectedStudent && (
        <>
          <section className="resource-overview">
            <div className="resource-overview-heading">
              <div className="resource-intro-icon">
                <GraduationCap size={23} />
              </div>

              <div>
                <h2>Learning support overview</h2>

                <p>
                  {recommendedIds.length > 0
                    ? `${recommendedIds.length} learning resources suggested based on available student information.`
                    : 'Explore learning resources to support continued academic progress.'}
                </p>
              </div>
            </div>

            <div className="resource-student-metrics">
              <div className="resource-metric">
                <span>Latest recorded grade</span>

                <strong>
                  {metrics
                    ? `${metrics.curricular_units_grade}/20`
                    : 'N/A'}
                </strong>

                <small>Out of 20</small>
              </div>

              <div className="resource-metric">
                <span>Approved units</span>

                <strong>
                  {metrics
                    ? `${metrics.curricular_units_approved}/${metrics.curricular_units_enrolled}`
                    : 'N/A'}
                </strong>

                <small>Approved / enrolled</small>
              </div>

              <div className="resource-metric">
                <span>Units without evaluations</span>

                <strong>
                  {metrics
                    ? metrics.curricular_units_without_evaluations
                    : 'N/A'}
                </strong>

                <small>Latest academic record</small>
              </div>

              <div className="resource-metric">
                <span>Academic risk</span>

                <strong
                  className={`risk-value ${
                    academicPrediction?.result.risk_level || 'unknown'
                  }`}
                >
                  {academicPrediction?.result.risk_level || 'N/A'}
                </strong>

                <small>Mock prediction</small>
              </div>
            </div>
          </section>

          {!metrics && (
            <div className="demo-notice">
              <AlertTriangle size={17} />

              <span>
                No academic record is available for this student. General
                learning resources are shown without personalised support flags.
              </span>
            </div>
          )}
        </>
      )}

      {/* Learning resources */}
      <section className="panel resources-panel">
        <div className="panel-heading">
          <div>
            <h2>Explore Resources</h2>

            <p>
              {filteredResources.length} resources available
              {recommendedIds.length > 0
                ? ` · ${recommendedIds.length} suggested for this student`
                : ''}
            </p>
          </div>

          <div className="search-box">
            <Search size={17} />

            <input
              placeholder="Search resources..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>
        </div>

        {/* Category filter */}
        <div className="resource-filters">
          <label htmlFor="resource-category">Category</label>

          <select
            id="resource-category"
            value={category}
            onChange={(event) => setCategory(event.target.value)}
          >
            {categories.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        {/* Resource cards */}
        <div className="resource-grid">
          {filteredResources.map((resource) => {
            const reason =
              recommendationReasons[resource.id] || resource.reason

            const isRecommended = Boolean(
              recommendationReasons[resource.id],
            )

            return (
              <article
                className={`resource-card ${
                  isRecommended ? 'recommended-resource' : ''
                }`}
                key={resource.id}
              >
                <div className="resource-card-top">
                  <div className="resource-icon">
                    <BookOpen size={21} />
                  </div>

                  <span className="resource-type">
                    {isRecommended ? 'Suggested' : resource.type}
                  </span>
                </div>

                <span className="resource-category">
                  {resource.category}
                </span>

                <h3>{resource.title}</h3>

                <p className="resource-description">
                  {resource.description}
                </p>

                <div className="resource-meta">
                  <span>
                    <Target size={15} />
                    {resource.level}
                  </span>

                  <span>
                    <Clock size={15} />
                    {resource.duration}
                  </span>
                </div>

                <div className="resource-reason">
                  <strong>
                    {isRecommended
                      ? 'Why suggested for this student?'
                      : 'Why this resource?'}
                  </strong>

                  <p>{reason}</p>
                </div>
              </article>
            )
          })}

          {filteredResources.length === 0 && (
            <p className="students-message">
              No resources match your search.
            </p>
          )}
        </div>
      </section>
    </div>
  )
}

export default LearningResourcesPage
