
import { useEffect, useState, type ReactNode } from 'react'
import axios from 'axios'
import StudentProfilePage from './StudentProfilePage'
import PredictionsPage from './PredictionsPage'
import LearningResourcesPage from './LearningResourcesPage'
import StudentsPage from './StudentsPage'
import ClustersPage from './ClustersPage'
import { NavLink, Routes, Route, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  Users,
  BrainCircuit,
  BookOpen,
  Network,
  Bell,
  Search,
  ChevronDown,
  TrendingUp,
  AlertTriangle,
  ArrowUpRight,
  Menu,
  X,
  GraduationCap,
  RefreshCw,
} from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from 'recharts'
import './App.css'

const API_URL = 'http://localhost:8001/api/v1'

const navigation = [
  { label: 'Dashboard', icon: LayoutDashboard },
  { label: 'Students', icon: Users },
  { label: 'Predictions', icon: BrainCircuit },
  { label: 'Learning Resources', icon: BookOpen },
  { label: 'Student Clusters', icon: Network },
]

const pageTitles: Record<string, string> = {
  '/': 'Dashboard',
  '/students': 'Students',
  '/predictions': 'Predictions',
  '/resources': 'Learning Resources',
  '/clusters': 'Student Clusters',
}

interface DashboardSummary {
  students: {
    total_students: number
    active_students: number
    inactive_students: number
  }
  predictions: {
    total_predictions: number
    academic_predictions: number
    dropout_predictions: number
    clustering_predictions: number
  }
  academic_risk: {
    low: number
    medium: number
    high: number
    unassessed: number
  }
  dropout_risk: {
    low: number
    medium: number
    high: number
    unassessed: number
  }
  recent_predictions: Prediction[]
  includes_mock_predictions: boolean
  generated_at: string
}

interface Prediction {
  id: string
  student_id: string
  model: {
    name: string
    model_type: string
    is_mock: boolean
  }
  result: {
    risk_level?: string
    predicted_pass_rate?: number
    dropout_probability?: number
    label?: string
    cluster_id?: number
  }
  created_at: string
}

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

const riskColors = {
  low: '#2563eb',
  medium: '#60a5fa',
  high: '#f59e0b',
}

function App() {
  const [mobileMenu, setMobileMenu] = useState(false)
  const location = useLocation()

  const activePage =
    location.pathname.startsWith('/students/')
      ? 'Student Profile'
      : pageTitles[location.pathname] ?? 'Dashboard'

  const paths: Record<string, string> = {
    Dashboard: '/',
    Students: '/students',
    Predictions: '/predictions',
    'Learning Resources': '/resources',
    'Student Clusters': '/clusters',
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileMenu ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-icon">
            <GraduationCap size={25} />
          </div>
          <div>
            <h2>EduPath <span>AI</span></h2>
            <p>STUDENT INTELLIGENCE</p>
          </div>
          <button
            className="mobile-close"
            onClick={() => setMobileMenu(false)}
          >
            <X />
          </button>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          {navigation.map(({ label, icon: Icon }) => (
            <NavLink
              key={label}
              to={paths[label]}
              end={label === 'Dashboard'}
              className={({ isActive }) =>
                `nav-item ${isActive ? 'active' : ''}`
              }
              onClick={() => setMobileMenu(false)}
            >
              <Icon size={19} />
              <span>{label}</span>
              {label === 'Predictions' && (
                <span className="nav-badge">3</span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="help-card">
            <div className="help-icon">
              <BrainCircuit size={20} />
            </div>
            <h3>Early insights.<br />Better outcomes.</h3>
            <p>Use student insights to support academic success.</p>
          </div>

          <div className="profile">
            <div className="avatar">AD</div>
            <div className="profile-info">
              <strong>Admin User</strong>
              <span>Administrator</span>
            </div>
            <ChevronDown size={16} />
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <button
            className="mobile-menu"
            onClick={() => setMobileMenu(true)}
          >
            <Menu />
          </button>

          <div className="breadcrumb">
            Workspace <span>/</span> <strong>{activePage}</strong>
          </div>

          <div className="topbar-actions">
            <div className="search-box">
              <Search size={17} />
              <input placeholder="Search students..." />
              <kbd>⌘ K</kbd>
            </div>

            <button
              className="notification-button"
              aria-label="Notifications"
            >
              <Bell size={19} />
              <span />
            </button>

            <div className="top-avatar">AD</div>
          </div>
        </header>

        <div className="page-content">
          <Routes>
            <Route path="/clusters" element={<ClustersPage />} />
            <Route path="/resources" element={<LearningResourcesPage />} />
            <Route path="/predictions" element={<PredictionsPage />} />
            <Route
              path="/students/:studentId"
              element={<StudentProfilePage />}
            />
            <Route path="/students" element={<StudentsPage />} />
            <Route path="/" element={<DashboardPage />} />
            <Route path="*" element={<DashboardPage />} />
          </Routes>
        </div>
      </main>

      {mobileMenu && (
        <button
          className="mobile-overlay"
          onClick={() => setMobileMenu(false)}
          aria-label="Close navigation"
        />
      )}
    </div>
  )
}

function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [students, setStudents] = useState<Student[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchDashboard = async () => {
    try {
      setLoading(true)
      setError('')

      const [summaryResponse, studentsResponse] = await Promise.all([
        axios.get<DashboardSummary>(`${API_URL}/dashboard/summary`),
        axios.get<StudentResponse>(`${API_URL}/students`, {
          params: { page: 1, page_size: 100 },
        }),
      ])

      setSummary(summaryResponse.data)
      setStudents(studentsResponse.data.items)
    } catch {
      setError(
        'Unable to load dashboard information. Please check that the backend is running.',
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDashboard()
  }, [])

  const studentLookup = new Map(
    students.map((student) => [student.id, student]),
  )

  const academicRiskData = summary
    ? [
        { name: 'Low Risk', value: summary.academic_risk.low, color: riskColors.low },
        { name: 'Medium Risk', value: summary.academic_risk.medium, color: riskColors.medium },
        { name: 'High Risk', value: summary.academic_risk.high, color: riskColors.high },
      ]
    : []

  const dropoutRiskData = summary
    ? [
        { name: 'Low Risk', value: summary.dropout_risk.low, color: riskColors.low },
        { name: 'Medium Risk', value: summary.dropout_risk.medium, color: riskColors.medium },
        { name: 'High Risk', value: summary.dropout_risk.high, color: riskColors.high },
      ]
    : []

  const recentStudents = summary
    ? summary.recent_predictions
        .filter((prediction) =>
          prediction.model.model_type !== 'clustering',
        )
        .slice(0, 5)
    : []

  return (
    <>
      <section className="welcome-section">
        <div>
          <div className="eyebrow">
            <span className="live-dot" /> STUDENT SUCCESS OVERVIEW
          </div>
          <h1>Dashboard overview</h1>
          <p>
            Monitor academic performance and identify students who may need support.
          </p>
        </div>

        <button
          className="refresh-button"
          onClick={fetchDashboard}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </section>

      <div className="demo-notice">
        <AlertTriangle size={17} />
        <span>
          <strong>Demonstration data:</strong> Statistics are retrieved from
          the backend. Prediction results currently come from simulated
          models, not trained machine learning models.
        </span>
      </div>

      {loading ? (
        <div className="panel students-message">
          Loading dashboard statistics...
        </div>
      ) : error ? (
        <div className="panel students-message error-message">
          {error}
        </div>
      ) : summary ? (
        <>
          <section className="stats-grid">
            <StatCard
              title="Total Students"
              value={summary.students.total_students.toLocaleString()}
              icon={<Users />}
              detail={`${summary.students.active_students} active students`}
            />

            <StatCard
              title="Total Predictions"
              value={summary.predictions.total_predictions.toLocaleString()}
              icon={<BrainCircuit />}
              detail={`${summary.predictions.academic_predictions} academic predictions`}
            />

            <StatCard
              title="High Academic Risk"
              value={summary.academic_risk.high.toString()}
              icon={<AlertTriangle />}
              detail="Students requiring attention"
            />

            <StatCard
              title="High Dropout Risk"
              value={summary.dropout_risk.high.toString()}
              icon={<GraduationCap />}
              detail="Simulated risk estimates"
            />
          </section>

          <section className="charts-grid">
            <div className="panel performance-panel">
              <div className="panel-heading">
                <div>
                  <h2>Academic risk distribution</h2>
                  <p>Students by predicted academic risk level</p>
                </div>
              </div>

              <div className="performance-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={academicRiskData}
                    margin={{ top: 12, right: 8, left: -20, bottom: 0 }}
                  >
                    <CartesianGrid
                      strokeDasharray="3 3"
                      vertical={false}
                      stroke="#edf1f7"
                    />
                    <XAxis
                      dataKey="name"
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: '#94a3b8', fontSize: 12 }}
                    />
                    <YAxis
                      axisLine={false}
                      tickLine={false}
                      allowDecimals={false}
                      tick={{ fill: '#94a3b8', fontSize: 12 }}
                    />
                    <Tooltip />
                    <Bar dataKey="value" name="Students" radius={[6, 6, 0, 0]}>
                      {academicRiskData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel risk-panel">
              <div className="panel-heading">
                <div>
                  <h2>Dropout risk distribution</h2>
                  <p>Simulated dropout risk categories</p>
                </div>
              </div>

              <div className="risk-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={dropoutRiskData}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={67}
                      outerRadius={91}
                      paddingAngle={4}
                      stroke="none"
                    >
                      {dropoutRiskData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>

                <div className="donut-label">
                  <strong>{summary.students.total_students}</strong>
                  <span>Students</span>
                </div>
              </div>

              <div className="risk-legend">
                {dropoutRiskData.map((risk) => (
                  <div className="risk-legend-item" key={risk.name}>
                    <span className="legend-name">
                      <i style={{ background: risk.color }} />
                      {risk.name}
                    </span>
                    <strong>{risk.value}</strong>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section className="panel students-panel">
            <div className="panel-heading">
              <div>
                <h2>Recent student predictions</h2>
                <p>Latest academic and dropout prediction records</p>
              </div>

              <NavLink className="view-all" to="/predictions">
                View all predictions <ArrowUpRight size={15} />
              </NavLink>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>STUDENT</th>
                    <th>STUDENT ID</th>
                    <th>PREDICTION TYPE</th>
                    <th>RESULT</th>
                    <th>RISK LEVEL</th>
                    <th />
                  </tr>
                </thead>

                <tbody>
                  {recentStudents.map((prediction) => {
                    const student = studentLookup.get(prediction.student_id)
                    const risk = prediction.result.risk_level || 'Not applicable'

                    const result =
                      prediction.result.predicted_pass_rate !== undefined
                        ? `${(prediction.result.predicted_pass_rate * 100).toFixed(2)}% pass rate`
                        : prediction.result.dropout_probability !== undefined
                          ? `${(prediction.result.dropout_probability * 100).toFixed(2)}% dropout probability`
                          : 'Unavailable'

                    return (
                      <tr key={prediction.id}>
                        <td>
                          <div className="student-name">
                            <div className="student-avatar">
                              {student
                                ? `${student.first_name[0]}${student.last_name[0]}`
                                : '?'}
                            </div>
                            <strong>
                              {student
                                ? `${student.first_name} ${student.last_name}`
                                : 'Unknown student'}
                            </strong>
                          </div>
                        </td>

                        <td className="muted-cell">
                          {student?.student_code || '—'}
                        </td>

                        <td className="muted-cell">
                          {prediction.model.model_type === 'academic'
                            ? 'Academic'
                            : 'Dropout'}
                        </td>

                        <td>
                          <strong>{result}</strong>
                        </td>

                        <td>
                          <span
                            className={`risk-pill ${
                              risk === 'high'
                                ? 'high'
                                : risk === 'medium'
                                  ? 'medium'
                                  : risk === 'low'
                                    ? 'low'
                                    : ''
                            }`}
                          >
                            {risk}
                          </span>
                        </td>

                        <td>
                          {student && (
                            <NavLink
                              to={`/students/${student.id}`}
                              className="row-action"
                              aria-label={`View ${student.first_name}`}
                            >
                              <ArrowUpRight size={17} />
                            </NavLink>
                          )}
                        </td>
                      </tr>
                    )
                  })}

                  {recentStudents.length === 0 && (
                    <tr>
                      <td colSpan={6}>No recent predictions available.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>

          <footer className="footer">
            EduPath AI <span>•</span> Student Performance & Dropout Early Warning
            System <span>•</span> {summary.includes_mock_predictions ? 'Mock predictions' : 'Backend data'}
          </footer>
        </>
      ) : null}
    </>
  )
}

function StatCard({
  title,
  value,
  icon,
  detail,
}: {
  title: string
  value: string
  icon: ReactNode
  detail: string
}) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{title}</span>
        <div className="stat-icon">{icon}</div>
      </div>

      <div className="stat-value">{value}</div>

      <div className="stat-bottom">
        <span className="stat-change positive">
          <TrendingUp size={14} />
          Live data
        </span>
        <span>{detail}</span>
      </div>
    </div>
  )
}

export default App
