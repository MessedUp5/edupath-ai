import { useEffect, useState } from 'react'
import axios from 'axios'
import { useNavigate } from 'react-router-dom'
import {
  Search,
  ChevronLeft,
  ChevronRight,
  Users,
  RefreshCw,
  ArrowUpRight,
  Plus,
  Pencil,
  UserX,
  X,
  Save,
} from 'lucide-react'

interface Student {
  id: string
  student_code: string
  first_name: string | null
  last_name: string | null
  email: string | null
  programme: string | null
  is_active: boolean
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

interface StudentFormData {
  student_code: string
  first_name: string
  last_name: string
  email: string
  programme: string
}

const API_URL = 'http://localhost:8001/api/v1'

const emptyForm: StudentFormData = {
  student_code: '',
  first_name: '',
  last_name: '',
  email: '',
  programme: '',
}

function getErrorMessage(error: unknown, fallback: string) {
  if (axios.isAxiosError(error)) {
    return (
      error.response?.data?.message ||
      error.response?.data?.detail ||
      fallback
    )
  }

  return fallback
}

function StudentsPage() {
  const navigate = useNavigate()

  const [students, setStudents] = useState<Student[]>([])
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [totalStudents, setTotalStudents] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  const [modalOpen, setModalOpen] = useState(false)
  const [editingStudent, setEditingStudent] = useState<Student | null>(null)
  const [formData, setFormData] = useState<StudentFormData>(emptyForm)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  useEffect(() => {
    const fetchStudents = async () => {
      try {
        setLoading(true)
        setError('')

        const response = await axios.get<StudentResponse>(
          `${API_URL}/students`,
          {
            params: {
              page,
              page_size: 10,
            },
          },
        )

        setStudents(response.data.items)
        setTotalPages(response.data.pagination.total_pages)
        setTotalStudents(response.data.pagination.total_items)
      } catch {
        setError(
          'Unable to load students. Please check that the backend is running.',
        )
      } finally {
        setLoading(false)
      }
    }

    fetchStudents()
  }, [page, refreshKey])

  const filteredStudents = students.filter((student) => {
    const searchText = search.toLowerCase()

    return (
      student.student_code.toLowerCase().includes(searchText) ||
      (student.first_name ?? '').toLowerCase().includes(searchText) ||
      (student.last_name ?? '').toLowerCase().includes(searchText) ||
      (student.programme ?? '').toLowerCase().includes(searchText) ||
      (student.email ?? '').toLowerCase().includes(searchText)
    )
  })

  const openCreateModal = () => {
    setEditingStudent(null)
    setFormData(emptyForm)
    setFormError('')
    setModalOpen(true)
  }

  const openEditModal = (student: Student) => {
    setEditingStudent(student)

    setFormData({
      student_code: student.student_code,
      first_name: student.first_name ?? '',
      last_name: student.last_name ?? '',
      email: student.email ?? '',
      programme: student.programme ?? '',
    })

    setFormError('')
    setModalOpen(true)
  }

  const closeModal = () => {
    if (saving) return

    setModalOpen(false)
    setEditingStudent(null)
    setFormData(emptyForm)
    setFormError('')
  }

  const handleFormChange = (
    field: keyof StudentFormData,
    value: string,
  ) => {
    setFormData((current) => ({
      ...current,
      [field]: value,
    }))
  }

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setFormError('')
    setSuccessMessage('')

    if (!formData.student_code.trim()) {
      setFormError('Student ID is required.')
      return
    }

    const payload = {
      student_code: formData.student_code.trim(),
      first_name: formData.first_name.trim() || null,
      last_name: formData.last_name.trim() || null,
      email: formData.email.trim() || null,
      programme: formData.programme.trim() || null,
    }

    try {
      setSaving(true)

      if (editingStudent) {
        await axios.patch(
          `${API_URL}/students/${editingStudent.id}`,
          payload,
        )

        setSuccessMessage('Student details updated successfully.')
      } else {
        await axios.post(`${API_URL}/students`, payload)

        setSuccessMessage('Student added successfully.')
      }

      setModalOpen(false)
      setEditingStudent(null)
      setFormData(emptyForm)

      if (!editingStudent && page !== 1) {
        setPage(1)
      }

      setRefreshKey((current) => current + 1)
    } catch (err) {
      setFormError(
        getErrorMessage(
          err,
          'Unable to save student details. Please try again.',
        ),
      )
    } finally {
      setSaving(false)
    }
  }

  const handleDeactivate = async (student: Student) => {
    const studentName =
      [student.first_name, student.last_name]
        .filter(Boolean)
        .join(' ') || student.student_code

    const confirmed = window.confirm(
      `Are you sure you want to deactivate ${studentName}? This student record will be retained but marked as inactive.`,
    )

    if (!confirmed) return

    setSuccessMessage('')
    setError('')

    try {
      await axios.delete(`${API_URL}/students/${student.id}`)

      setSuccessMessage(`${student.student_code} was deactivated.`)
      setRefreshKey((current) => current + 1)
    } catch (err) {
      setError(
        getErrorMessage(
          err,
          'Unable to deactivate this student. Please try again.',
        ),
      )
    }
  }

  return (
    <div className="students-page">
      <section className="welcome-section">
        <div>
          <div className="eyebrow">
            <span className="live-dot" /> STUDENT DIRECTORY
          </div>
          <h1>Students</h1>
          <p>
            View and manage student records across academic programmes.
          </p>
        </div>

        <button className="student-primary-button" onClick={openCreateModal}>
          <Plus size={17} />
          Add Student
        </button>
      </section>

      <div className="demo-notice">
        <Users size={17} />
        <span>
          These are synthetic demonstration records generated by the backend,
          not real student information.
        </span>
      </div>

      {successMessage && (
        <div className="student-success-message">
          {successMessage}
          <button
            onClick={() => setSuccessMessage('')}
            aria-label="Dismiss message"
          >
            <X size={15} />
          </button>
        </div>
      )}

      <section className="panel students-panel">
        <div className="panel-heading">
          <div>
            <h2>All Students</h2>
            <p>{totalStudents} student records</p>
          </div>

          <div className="search-box">
            <Search size={17} />
            <input
              placeholder="Search this page..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>
        </div>

        {loading ? (
          <p className="students-message">Loading student records...</p>
        ) : error ? (
          <p className="students-message error-message">{error}</p>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>STUDENT</th>
                    <th>STUDENT ID</th>
                    <th>EMAIL</th>
                    <th>PROGRAMME</th>
                    <th>STATUS</th>
                    <th>ACTIONS</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredStudents.map((student) => {
                    const fullName =
                      [student.first_name, student.last_name]
                        .filter(Boolean)
                        .join(' ') || 'Unnamed student'

                    const initials =
                      `${student.first_name?.[0] ?? ''}${student.last_name?.[0] ?? ''}` ||
                      'S'

                    return (
                      <tr
                        key={student.id}
                        className="clickable-student-row"
                        onClick={() =>
                          navigate(`/students/${student.id}`)
                        }
                      >
                        <td>
                          <div className="student-name">
                            <div className="student-avatar">
                              {initials}
                            </div>
                            <strong>{fullName}</strong>
                          </div>
                        </td>

                        <td className="muted-cell">
                          {student.student_code}
                        </td>

                        <td className="muted-cell">
                          {student.email || '—'}
                        </td>

                        <td className="muted-cell">
                          {student.programme || '—'}
                        </td>

                        <td>
                          <span
                            className={`risk-pill ${
                              student.is_active ? 'low' : 'high'
                            }`}
                          >
                            {student.is_active ? 'Active' : 'Inactive'}
                          </span>
                        </td>

                        <td>
                          <div className="student-row-actions">
                            <button
                              className="row-action"
                              aria-label={`Edit ${fullName}`}
                              title="Edit student"
                              onClick={(event) => {
                                event.stopPropagation()
                                openEditModal(student)
                              }}
                            >
                              <Pencil size={16} />
                            </button>

                            {student.is_active && (
                              <button
                                className="row-action student-deactivate-button"
                                aria-label={`Deactivate ${fullName}`}
                                title="Deactivate student"
                                onClick={(event) => {
                                  event.stopPropagation()
                                  handleDeactivate(student)
                                }}
                              >
                                <UserX size={16} />
                              </button>
                            )}

                            <button
                              className="row-action"
                              aria-label={`View ${fullName}`}
                              title="View student profile"
                              onClick={(event) => {
                                event.stopPropagation()
                                navigate(`/students/${student.id}`)
                              }}
                            >
                              <ArrowUpRight size={17} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    )
                  })}

                  {filteredStudents.length === 0 && (
                    <tr>
                      <td colSpan={6}>
                        No matching students found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <div className="students-pagination">
              <span>
                Page {page} of {totalPages}
              </span>

              <div>
                <button
                  className="row-action"
                  disabled={page === 1}
                  onClick={() => setPage((current) => current - 1)}
                  aria-label="Previous page"
                >
                  <ChevronLeft size={18} />
                </button>

                <button
                  className="row-action"
                  disabled={page === totalPages}
                  onClick={() => setPage((current) => current + 1)}
                  aria-label="Next page"
                >
                  <ChevronRight size={18} />
                </button>

                <button
                  className="row-action"
                  onClick={() => {
                    setPage(1)
                    setSearch('')
                    setRefreshKey((current) => current + 1)
                  }}
                  aria-label="Refresh student list"
                >
                  <RefreshCw size={16} />
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      {modalOpen && (
        <div className="student-modal-overlay">
          <div
            className="student-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="student-modal-title"
          >
            <div className="student-modal-heading">
              <div>
                <h2 id="student-modal-title">
                  {editingStudent ? 'Edit Student' : 'Add New Student'}
                </h2>
                <p>
                  {editingStudent
                    ? 'Update the student record details.'
                    : 'Enter the details for the new student record.'}
                </p>
              </div>

              <button
                className="student-modal-close"
                onClick={closeModal}
                disabled={saving}
                aria-label="Close form"
              >
                <X size={19} />
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <div className="student-form-grid">
                <label>
                  Student ID *
                  <input
                    value={formData.student_code}
                    onChange={(event) =>
                      handleFormChange('student_code', event.target.value)
                    }
                    placeholder="e.g. STU001"
                    maxLength={64}
                    required
                  />
                </label>

                <label>
                  Programme
                  <input
                    value={formData.programme}
                    onChange={(event) =>
                      handleFormChange('programme', event.target.value)
                    }
                    placeholder="Programme name"
                    maxLength={150}
                  />
                </label>

                <label>
                  First Name
                  <input
                    value={formData.first_name}
                    onChange={(event) =>
                      handleFormChange('first_name', event.target.value)
                    }
                    placeholder="First name"
                    maxLength={100}
                  />
                </label>

                <label>
                  Last Name
                  <input
                    value={formData.last_name}
                    onChange={(event) =>
                      handleFormChange('last_name', event.target.value)
                    }
                    placeholder="Last name"
                    maxLength={100}
                  />
                </label>

                <label className="student-form-full">
                  Email Address
                  <input
                    type="email"
                    value={formData.email}
                    onChange={(event) =>
                      handleFormChange('email', event.target.value)
                    }
                    placeholder="student@example.com"
                  />
                </label>
              </div>

              {formError && (
                <p className="student-form-error">{formError}</p>
              )}

              <div className="student-modal-actions">
                <button
                  type="button"
                  className="student-secondary-button"
                  onClick={closeModal}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="student-primary-button"
                  disabled={saving}
                >
                  <Save size={16} />
                  {saving
                    ? 'Saving...'
                    : editingStudent
                      ? 'Save Changes'
                      : 'Create Student'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

export default StudentsPage