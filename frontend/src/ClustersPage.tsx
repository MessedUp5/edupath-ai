
import { useCallback, useEffect, useState } from 'react'
import axios from 'axios'
import {
  Users,
  ArrowUpRight,
  Layers3,
  AlertCircle,
  X,
  Search,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'

interface Student {
  id: string
  student_code: string
  first_name: string | null
  last_name: string | null
  programme: string | null
}

interface Pagination {
  total_items: number
  total_pages: number
  page: number
  page_size: number
}

interface StudentListResponse {
  items: Student[]
  pagination: Pagination
}

interface ClusterSummary {
  cluster_id: number
  label: string
  description: string | null
  student_count: number
  characteristics: Record<string, unknown>
}

interface ClusterDistributionResponse {
  model: {
    is_mock: boolean
  }
  total_students: number
  clusters: ClusterSummary[]
  generated_at: string
}

interface ClusterGroup extends ClusterSummary {
  students: Student[]
}

const API_URL = 'http://localhost:8001/api/v1'
const PREVIEW_SIZE = 5
const MODAL_PAGE_SIZE = 20

function getStudentName(student: Student) {
  return `${student.first_name ?? ''} ${student.last_name ?? ''}`.trim()
}

function ClustersPage() {
  const navigate = useNavigate()

  const [clusters, setClusters] = useState<ClusterGroup[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [totalStudents, setTotalStudents] = useState(0)
  const [isMock, setIsMock] = useState(true)

  const [selectedCluster, setSelectedCluster] =
    useState<ClusterSummary | null>(null)
  const [modalStudents, setModalStudents] = useState<Student[]>([])
  const [modalLoading, setModalLoading] = useState(false)
  const [modalError, setModalError] = useState('')
  const [searchTerm, setSearchTerm] = useState('')
  const [currentPage, setCurrentPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [totalModalStudents, setTotalModalStudents] = useState(0)

  const fetchClusterStudents = async (
    clusterId: number,
  ): Promise<Student[]> => {
    const response = await axios.get<StudentListResponse>(
      `${API_URL}/clusters/${clusterId}/students`,
      {
        params: {
          page: 1,
          page_size: PREVIEW_SIZE,
        },
      },
    )

    return response.data.items
  }

  const fetchClusters = useCallback(async () => {
    try {
      const response = await axios.get<ClusterDistributionResponse>(
        `${API_URL}/clusters`,
      )

      const distribution = response.data

      setTotalStudents(distribution.total_students)
      setIsMock(distribution.model.is_mock)

      const clusterGroups = await Promise.all(
        distribution.clusters.map(async (cluster) => ({
          ...cluster,
          students: await fetchClusterStudents(cluster.cluster_id),
        })),
      )

      setClusters(clusterGroups)
    } catch (err) {
      console.error('Failed to load student clusters:', err)
      setError(
        'Unable to load student clusters. Please check that the backend is running.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void Promise.resolve().then(fetchClusters)
  }, [fetchClusters])

  const fetchModalStudents = useCallback(
    async (clusterId: number, page: number) => {
      setModalLoading(true)
      setModalError('')

      try {
        const response = await axios.get<StudentListResponse>(
          `${API_URL}/clusters/${clusterId}/students`,
          {
            params: {
              page,
              page_size: MODAL_PAGE_SIZE,
            },
          },
        )

        setModalStudents(response.data.items)
        setTotalPages(response.data.pagination.total_pages)
        setTotalModalStudents(response.data.pagination.total_items)
      } catch (err) {
        console.error('Failed to load cluster students:', err)
        setModalError('Unable to load students. Please try again.')
      } finally {
        setModalLoading(false)
      }
    },
    [],
  )

  const openClusterStudents = (cluster: ClusterSummary) => {
    setSelectedCluster(cluster)
    setSearchTerm('')
    setCurrentPage(1)
    setModalStudents([])
    setModalError('')
    void fetchModalStudents(cluster.cluster_id, 1)
  }

  const changePage = (page: number) => {
    if (!selectedCluster || page < 1 || page > totalPages) return

    setCurrentPage(page)
    void fetchModalStudents(selectedCluster.cluster_id, page)
  }

  const filteredStudents = modalStudents.filter((student) => {
    const query = searchTerm.toLowerCase()

    return (
      getStudentName(student).toLowerCase().includes(query) ||
      student.student_code.toLowerCase().includes(query)
    )
  })

  const assignedStudents = clusters.reduce(
    (total, cluster) => total + cluster.student_count,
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

      {isMock && (
        <div className="demo-notice">
          <AlertCircle size={18} />
          <span>
            Cluster assignments currently come from the backend's simulated
            clustering provider. These are not results from a trained K-Means
            model.
          </span>
        </div>
      )}

      <section className="cluster-stats">
        <div className="cluster-stat-card">
          <div className="cluster-stat-icon">
            <Users size={20} />
          </div>
          <div>
            <p>Active students</p>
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
        <section className="panel clusters-panel">
          <div className="panel-heading">
            <div>
              <h2>Cluster Overview</h2>
              <p>Student groups based on the current clustering model.</p>
            </div>
          </div>

          {clusters.length === 0 ? (
            <p className="students-message">
              No cluster assignments are currently available.
            </p>
          ) : (
            <div className="cluster-grid">
              {clusters.map((cluster) => {
                const engagement =
                  cluster.characteristics.engagement_level

                return (
                  <article
                    className="cluster-card"
                    key={cluster.cluster_id}
                  >
                    <div className="cluster-card-top">
                      <div className="cluster-number">
                        <Layers3 size={21} />
                      </div>
                      <span className="cluster-tag">
                        Cluster {cluster.cluster_id}
                      </span>
                    </div>

                    <h3>{cluster.label}</h3>

                    <p className="cluster-description">
                      {cluster.description || 'No description available.'}
                    </p>

                    <div className="cluster-details">
                      <div>
                        <span>Students</span>
                        <strong>{cluster.student_count}</strong>
                      </div>

                      <div>
                        <span>Engagement</span>
                        <strong className="engagement-value">
                          {typeof engagement === 'string'
                            ? engagement
                            : 'Not specified'}
                        </strong>
                      </div>
                    </div>

                    <div className="cluster-student-list">
                      <h4>Student preview</h4>

                      {cluster.students.length === 0 ? (
                        <p className="students-message">
                          No students in this cluster.
                        </p>
                      ) : (
                        cluster.students.map((student) => (
                          <button
                            type="button"
                            key={student.id}
                            className="cluster-student-row"
                            onClick={() =>
                              navigate(`/students/${student.id}`)
                            }
                          >
                            <span>
                              {getStudentName(student) || 'Unnamed student'}
                              <small>{student.student_code}</small>
                            </span>
                            <ArrowUpRight size={16} />
                          </button>
                        ))
                      )}

                      {cluster.student_count > PREVIEW_SIZE && (
                        <button
                          type="button"
                          className="cluster-more"
                          onClick={() => openClusterStudents(cluster)}
                        >
                          View all {cluster.student_count} students
                          <ArrowUpRight size={15} />
                        </button>
                      )}
                    </div>
                  </article>
                )
              })}
            </div>
          )}
        </section>
      )}

      {selectedCluster && (
        <div
          className="cluster-modal-overlay"
          onClick={() => setSelectedCluster(null)}
        >
          <section
            className="cluster-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="cluster-modal-title"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="cluster-modal-header">
              <div>
                <span className="cluster-tag">
                  Cluster {selectedCluster.cluster_id}
                </span>
                <h2 id="cluster-modal-title">
                  {selectedCluster.label}
                </h2>
                <p>
                  {totalModalStudents} students belong to this cluster.
                </p>
              </div>

              <button
                type="button"
                className="cluster-modal-close"
                aria-label="Close"
                onClick={() => setSelectedCluster(null)}
              >
                <X size={21} />
              </button>
            </div>

            <div className="cluster-modal-search">
              <Search size={18} />
              <input
                type="search"
                placeholder="Search by student name or ID..."
                value={searchTerm}
                onChange={(event) => setSearchTerm(event.target.value)}
              />
            </div>

            {modalLoading ? (
              <p className="students-message">Loading students...</p>
            ) : modalError ? (
              <p className="students-message error-message">
                {modalError}
              </p>
            ) : filteredStudents.length === 0 ? (
              <p className="students-message">
                No students found on this page matching your search.
              </p>
            ) : (
              <div className="cluster-modal-students">
                {filteredStudents.map((student) => (
                  <button
                    type="button"
                    key={student.id}
                    className="cluster-student-row"
                    onClick={() => navigate(`/students/${student.id}`)}
                  >
                    <span>
                      {getStudentName(student) || 'Unnamed student'}
                      <small>
                        {student.student_code}
                        {student.programme
                          ? ` · ${student.programme}`
                          : ''}
                      </small>
                    </span>
                    <ArrowUpRight size={16} />
                  </button>
                ))}
              </div>
            )}

            <div className="cluster-modal-footer">
              <span>
                Page {currentPage} of {totalPages}
              </span>

              <div>
                <button
                  type="button"
                  aria-label="Previous page"
                  disabled={currentPage <= 1 || modalLoading}
                  onClick={() => changePage(currentPage - 1)}
                >
                  <ChevronLeft size={18} />
                </button>

                <button
                  type="button"
                  aria-label="Next page"
                  disabled={currentPage >= totalPages || modalLoading}
                  onClick={() => changePage(currentPage + 1)}
                >
                  <ChevronRight size={18} />
                </button>
              </div>
            </div>
          </section>
        </div>
      )}
    </div>
  )
}

export default ClustersPage
