import { BookOpen, Clock, GraduationCap, Lightbulb, Search, Target } from 'lucide-react'
import { useState } from 'react'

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
    description: 'Build a foundation in programming concepts, variables, conditions and loops.',
    level: 'Beginner',
    duration: '3 hours',
    reason: 'Useful for strengthening foundational technical knowledge.',
    type: 'Course',
  },
  {
    id: 2,
    title: 'Understanding Database Fundamentals',
    category: 'Database Systems',
    description: 'Learn relational databases, SQL queries and basic database design.',
    level: 'Beginner',
    duration: '2 hours',
    reason: 'Supports improvement in core information systems concepts.',
    type: 'Learning module',
  },
  {
    id: 3,
    title: 'Problem Solving with Mathematics',
    category: 'Mathematics',
    description: 'Practise logical reasoning, mathematical foundations and problem-solving.',
    level: 'Intermediate',
    duration: '4 hours',
    reason: 'Provides additional practice for students who need academic support.',
    type: 'Practice',
  },
  {
    id: 4,
    title: 'Effective Study Strategies',
    category: 'Study Skills',
    description: 'Explore time management, active recall and structured revision techniques.',
    level: 'Beginner',
    duration: '1 hour',
    reason: 'Can help students organise their learning and study routines.',
    type: 'Guide',
  },
  {
    id: 5,
    title: 'Academic Writing Essentials',
    category: 'Communication',
    description: 'Improve academic writing, referencing and assignment preparation.',
    level: 'Beginner',
    duration: '2 hours',
    reason: 'Helps strengthen communication and coursework skills.',
    type: 'Guide',
  },
  {
    id: 6,
    title: 'Introduction to Data Analysis',
    category: 'Data Analytics',
    description: 'Understand datasets, descriptive statistics and basic data interpretation.',
    level: 'Intermediate',
    duration: '3 hours',
    reason: 'Builds analytical skills for information systems coursework.',
    type: 'Course',
  },
]

function LearningResourcesPage() {
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All')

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
      <section className="welcome-section">
        <div>
          <div className="eyebrow">
            <span className="live-dot" /> LEARNING SUPPORT
          </div>
          <h1>Learning Resources</h1>
          <p>
            Explore learning materials designed to support academic progress
            and strengthen essential skills.
          </p>
        </div>
      </section>

      <div className="demo-notice">
        <Lightbulb size={18} />
        <span>
          These are sample learning resources. Recommendations currently use
          transparent guidance rules, not trained machine learning models.
        </span>
      </div>

      <section className="resource-intro">
        <div className="resource-intro-icon">
          <GraduationCap size={27} />
        </div>
        <div>
          <h2>Build your learning path</h2>
          <p>
            Find relevant materials, practise important concepts and develop
            your academic skills at your own pace.
          </p>
        </div>
      </section>

      <section className="panel resources-panel">
        <div className="panel-heading">
          <div>
            <h2>Explore Resources</h2>
            <p>{filteredResources.length} resources available</p>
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

        <div className="resource-grid">
          {filteredResources.map((resource) => (
            <article className="resource-card" key={resource.id}>
              <div className="resource-card-top">
                <div className="resource-icon">
                  <BookOpen size={21} />
                </div>
                <span className="resource-type">{resource.type}</span>
              </div>

              <span className="resource-category">{resource.category}</span>
              <h3>{resource.title}</h3>
              <p className="resource-description">{resource.description}</p>

              <div className="resource-meta">
                <span>
                  <Target size={15} /> {resource.level}
                </span>
                <span>
                  <Clock size={15} /> {resource.duration}
                </span>
              </div>

              <div className="resource-reason">
                <strong>Why this resource?</strong>
                <p>{resource.reason}</p>
              </div>
            </article>
          ))}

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
