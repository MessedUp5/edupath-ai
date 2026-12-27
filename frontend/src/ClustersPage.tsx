
import { useEffect, useState } from 'react'
import axios from 'axios'
import {
  Users,
  ArrowUpRight,
  Layers3,
  AlertCircle,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'

interface Student {
  id: string
  student_code: string
  first_name: string | null
  last_name: string | null
  programme: string | null
}

interface Prediction {
  id: string
  student_id: string
  model?: {
    model_name?: string
    model_type?: string
    is_mock?: boolean
  }
  result?: {
    cluster_id?: number
    label?: string
    description?: string
    characteristics?: {
      engagement_level?: string
    }
  }
}

interface StudentResponse {
  items: Student[]
  pagination: {
    total_items: number
    total_pages: number
  }
}

interface ClusterGroup {
  clusterId: number
  label: string
  description: string
  engagement: string
  students: Student[]
}

const API_URL = 'http://localhost:8001/api/v1'

function ClustersPage() {
  const navigate = useNavigate()

  const [clusters, setClusters] = useState<ClusterGroup[]>([])
  const [unassignedStudents, setUnassignedStudents] = useState<Student[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [totalStudents, setTotalStudents] = useState(0)

  const fetchClusters = async () => {
    try {
      setLoading(true)
      setError('')

      // Fetch the first page of students.
      const firstResponse = await axios.get<StudentResponse>(
        `${API_URL}/students`,
        { params: { page: 1, page_size: 100 } },
      )

      let students = [...firstResponse.data.items]

      // Fetch any remaining pages so no students are missed.
      const totalPages = firstResponse.data.pagination.total_pages

      if (totalPages > 1) {
        const remainingResponses = await Promise.all(
          Array.from({ length: totalPages - 1 }, (_, index) =>
            axios.get<StudentResponse>(`${API_URL}/students`, {
              params: { page: index + 2, page_size: 100 },
            }),
          ),
        )

        remainingResponses.forEach((response) => {
          students = [...students, ...response.data.items]
        })
      }

      setTotalStudents(students.length)

      // Fetch predictions for every student.
      const predictionResponses = await Promise.all(
        students.map((student) =>
          axios.get<{ items: Prediction[] }>(
            `${API_URL}/students/${student.id}/predictions`,
          ),
        ),
      )

      const groups = new Map<number, ClusterGroup>()
      const unassigned: Student[] = []

      predictionResponses.forEach((response, index) => {
        const student = students[index]

        const clusterPrediction = response.data.items.find(
          (prediction) => prediction.model?.model_type === 'clustering',
        )

        const result = clusterPrediction?.result

        if (
          result?.cluster_id === undefined ||
          result.cluster_id === null
        ) {
          unassigned.push(student)
          return
        }

        const clusterId = result.cluster_id

        if (!groups.has(clusterId)) {
          groups.set(clusterId, {
            clusterId,
            label: result.label || `Cluster ${clusterId}`,
            description:
              result.description || 'No description available.',
            engagement:
              result.characteristics?.engagement_level || 'Not specified',
            students: [],
          })
        }

        groups.get(clusterId)?.students.push(student)
      })

      setClusters(
        Array.from(groups.values()).sort(
          (a, b) => a.clusterId - b.clusterId,
        ),
      )

      setUnassignedStudents(unassigned)
    } catch {
      setError(
        'Unable to load student clusters. Please check that the backend is running.',
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchClusters()
  }, [])

  const assignedStudents = clusters.reduce(
    (total, cluster) => total + cluster.students.length,
    0,
  )

  return (
    <div className="clusters-page">
      <section className="welcome-section">
        <div>
          <div className="eyebrow">
            <span className="live-dot" /> STUDENT ANALYTICS
          </div>
          <h1>Student Clusters</h1>
          <p>
            Explore groups of students with similar academic and engagement
            characteristics.
          </p>
        </div>
      </section>

      <div className="demo-notice">
        <AlertCircle size={18} />
        <span>
          Cluster assignments currently come from the backend's simulated
          clustering provider. These are not results from a trained K-Means
          model.
        </span>
      </div>

      <section className="cluster-stats">
        <div className="cluster-stat-card">
          <div className="cluster-stat-icon">
            <Users size={20} />
          </div>
          <div>
            <p>Students loaded</p>
            <h2>{totalStudents}</h2>
          </div>
        </div>

        <div className="cluster-stat-card">
          <div className="cluster-stat-icon">
            <Layers3 size={20} />
          </div>
          <div>
            <p>Clusters identified</p>
            <h2>{clusters.length}</h2>
          </div>
        </div>

        <div className="cluster-stat-card">
          <div className="cluster-stat-icon">
            <Users size={20} />
          </div>
          <div>
            <p>Students assigned</p>
            <h2>{assignedStudents}</h2>
          </div>
        </div>
      </section>

      {loading ? (
        <section className="panel clusters-panel">
          <p className="students-message">Loading student clusters...</p>
        </section>
      ) : error ? (
        <section className="panel clusters-panel">
          <p className="students-message error-message">{error}</p>
        </section>
      ) : (
        <>
          <section className="panel clusters-panel">
            <div className="panel-heading">
              <div>
                <h2>Cluster Overview</h2>
                <p>Student groups based on available clustering predictions</p>
              </div>
            </div>

            {clusters.length === 0 ? (
              <p className="students-message">
                No cluster assignments are currently available.
              </p>
            ) : (
              <div className="cluster-grid">
                {clusters.map((cluster) => (
                  <article className="cluster-card" key={cluster.clusterId}>
                    <div className="cluster-card-top">
                      <div className="cluster-number">
                        <Layers3 size={21} />
                      </div>
                      <span className="cluster-tag">
                        Cluster {cluster.clusterId}
                      </span>
                    </div>

                    <h3>{cluster.label}</h3>
                    <p className="cluster-description">
                      {cluster.description}
                    </p>

                    <div className="cluster-details">
                      <div>
                        <span>Students</span>
                        <strong>{cluster.students.length}</strong>
                      </div>
                      <div>
                        <span>Engagement</span>
                        <strong className="engagement-value">
                          {cluster.engagement}
                        </strong>
                      </div>
                    </div>

                    <div className="cluster-student-list">
                      <h4>Students in this cluster</h4>

                      {cluster.students.slice(0, 5).map((student) => (
                        <button
                          key={student.id}
                          className="cluster-student-row"
                          onClick={() =>
                            navigate(`/students/${student.id}`)
                          }
                        >
                          <span>
                            {(student.first_name ?? '')} {(student.last_name ?? '')}
                            <small>{student.student_code}</small>
                          </span>
                          <ArrowUpRight size={16} />
                        </button>
                      ))}

                      {cluster.students.length > 5 && (
                        <p className="cluster-more">
                          And {cluster.students.length - 5} more students
                        </p>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          <section className="panel clusters-panel">
            <div className="panel-heading">
              <div>
                <h2>Unassigned Students</h2>
                <p>
                  Students without an available cluster assignment.
                </p>
              </div>
              <span className="cluster-tag">
                {unassignedStudents.length} unassigned
              </span>
            </div>

            {unassignedStudents.length === 0 ? (
              <p className="students-message">
                All loaded students have cluster assignments.
              </p>
            ) : (
              <div className="cluster-student-list">
                {unassignedStudents.map((student) => (
                  <button
                    key={student.id}
                    className="cluster-student-row"
                    onClick={() =>
                      navigate(`/students/${student.id}`)
                    }
                  >
                    <span>
                      {(student.first_name ?? '')} {(student.last_name ?? '')}
                      <small>{student.student_code}</small>
                    </span>
                    <ArrowUpRight size={16} />
                  </button>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}

export default ClustersPage
