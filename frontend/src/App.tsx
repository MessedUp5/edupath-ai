import { useState, type ReactNode } from 'react'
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
  TrendingDown,
  GraduationCap,
  AlertTriangle,
  ArrowUpRight,
  Menu,
  X,
} from 'lucide-react'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from 'recharts'
import './App.css'

const navigation = [
  { label: 'Dashboard', icon: LayoutDashboard },
  { label: 'Students', icon: Users },
  { label: 'Predictions', icon: BrainCircuit },
  { label: 'Learning Resources', icon: BookOpen },
  { label: 'Student Clusters', icon: Network },
]

const performanceData = [
  { month: 'Jan', score: 65 },
  { month: 'Feb', score: 68 },
  { month: 'Mar', score: 64 },
  { month: 'Apr', score: 73 },
  { month: 'May', score: 71 },
  { month: 'Jun', score: 79 },
  { month: 'Jul', score: 82 },
  { month: 'Aug', score: 78 },
  { month: 'Sep', score: 86 },
  { month: 'Oct', score: 84 },
  { month: 'Nov', score: 89 },
  { month: 'Dec', score: 91 },
]

const riskData = [
  { name: 'Low Risk', value: 62, color: '#2563eb' },
  { name: 'Medium Risk', value: 25, color: '#60a5fa' },
  { name: 'High Risk', value: 13, color: '#f59e0b' },
]

const students = [
  { id: 'STU-001', name: 'Alex Johnson', course: 'Computer Science', score: '87%', risk: 'Low' },
  { id: 'STU-002', name: 'Sarah Williams', course: 'Information Systems', score: '52%', risk: 'High' },
  { id: 'STU-003', name: 'Michael Brown', course: 'Data Science', score: '74%', risk: 'Medium' },
  { id: 'STU-004', name: 'Emily Davis', course: 'Computer Science', score: '91%', risk: 'Low' },
]

const pageTitles: Record<string, string> = {
  '/': 'Dashboard',
  '/students': 'Students',
  '/predictions': 'Predictions',
  '/resources': 'Learning Resources',
  '/clusters': 'Student Clusters',
}

function App() {
  const [mobileMenu, setMobileMenu] = useState(false)
  const location = useLocation()

  const activePage = pageTitles[location.pathname] ?? 'Dashboard'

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

            <Route path="/students/:studentId" element={<StudentProfilePage />} />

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
        <div className="date-label">
          Academic Year 2026 <ChevronDown size={15} />
        </div>
      </section>

      <div className="demo-notice">
        <AlertTriangle size={17} />
        <span>
          <strong>Demo preview:</strong> All figures and student profiles on
          this screen are illustrative, not actual student records or trained
          ML predictions.
        </span>
      </div>

      <section className="stats-grid">
        <StatCard
          title="Total Students"
          value="1,248"
          change="+12.5%"
          positive
          icon={<Users />}
          detail="vs. previous semester"
        />
        <StatCard
          title="Average Performance"
          value="78.6%"
          change="+4.2%"
          positive
          icon={<TrendingUp />}
          detail="vs. previous semester"
        />
        <StatCard
          title="At-Risk Students"
          value="162"
          change="+2.4%"
          positive={false}
          icon={<AlertTriangle />}
          detail="students requiring attention"
        />
        <StatCard
          title="Predicted Pass Rate"
          value="86.3%"
          change="+3.8%"
          positive
          icon={<GraduationCap />}
          detail="illustrative estimate"
        />
      </section>

      <section className="charts-grid">
        <div className="panel performance-panel">
          <div className="panel-heading">
            <div>
              <h2>Academic performance</h2>
              <p>Illustrative average performance trend</p>
            </div>
            <button className="period-select">
              This year <ChevronDown size={14} />
            </button>
          </div>

          <div className="chart-legend">
            <span /> Average score
          </div>

          <div className="performance-chart">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={performanceData}
                margin={{ top: 12, right: 8, left: -20, bottom: 0 }}
              >
                <defs>
                  <linearGradient
                    id="scoreGradient"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop offset="0%" stopColor="#2563eb" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#2563eb" stopOpacity={0} />
                  </linearGradient>
                </defs>

                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="#edf1f7"
                />
                <XAxis
                  dataKey="month"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#94a3b8', fontSize: 12 }}
                />
                <YAxis
                  domain={[0, 100]}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#94a3b8', fontSize: 12 }}
                />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="score"
                  stroke="#2563eb"
                  strokeWidth={2.5}
                  fill="url(#scoreGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel risk-panel">
          <div className="panel-heading">
            <div>
              <h2>Student risk distribution</h2>
              <p>Illustrative student risk categories</p>
            </div>
            <button className="more-button">•••</button>
          </div>

          <div className="risk-chart">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={riskData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={67}
                  outerRadius={91}
                  paddingAngle={4}
                  stroke="none"
                >
                  {riskData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>

            <div className="donut-label">
              <strong>1,248</strong>
              <span>Students</span>
            </div>
          </div>

          <div className="risk-legend">
            {riskData.map((risk) => (
              <div className="risk-legend-item" key={risk.name}>
                <span className="legend-name">
                  <i style={{ background: risk.color }} />
                  {risk.name}
                </span>
                <strong>{risk.value}%</strong>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="panel students-panel">
        <div className="panel-heading">
          <div>
            <h2>Students requiring attention</h2>
            <p>Illustrative student records and risk levels</p>
          </div>

          <NavLink className="view-all" to="/students">
            View all students <ArrowUpRight size={15} />
          </NavLink>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>STUDENT</th>
                <th>STUDENT ID</th>
                <th>PROGRAMME</th>
                <th>PERFORMANCE</th>
                <th>RISK LEVEL</th>
                <th />
              </tr>
            </thead>

            <tbody>
              {students.map((student) => (
                <tr key={student.id}>
                  <td>
                    <div className="student-name">
                      <div className="student-avatar">
                        {student.name.split(' ').map((n) => n[0]).join('')}
                      </div>
                      <strong>{student.name}</strong>
                    </div>
                  </td>
                  <td className="muted-cell">{student.id}</td>
                  <td className="muted-cell">{student.course}</td>
                  <td><strong>{student.score}</strong></td>
                  <td>
                    <span className={`risk-pill ${student.risk.toLowerCase()}`}>
                      {student.risk} Risk
                    </span>
                  </td>
                  <td>
                    <button
                      className="row-action"
                      aria-label={`View ${student.name}`}
                    >
                      <ArrowUpRight size={17} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <footer className="footer">
        EduPath AI <span>•</span> Student Performance & Dropout Early Warning
        System <span>•</span> Demo interface
      </footer>
    </>
  )
}

function StatCard({
  title,
  value,
  change,
  positive,
  icon,
  detail,
}: {
  title: string
  value: string
  change: string
  positive: boolean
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
        <span className={`stat-change ${positive ? 'positive' : 'negative'}`}>
          {positive ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
          {change}
        </span>
        <span>{detail}</span>
      </div>
    </div>
  )
}

export default App
