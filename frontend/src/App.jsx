import { useState, useEffect } from 'react'
import axios from 'axios'
import './App.css'

const API_URL = 'http://localhost:8000'

function App() {
  const [urls, setUrls] = useState([])
  const [newUrl, setNewUrl] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  // Fetch all URLs on component mount and set up polling
  useEffect(() => {
    fetchUrls()
    const interval = setInterval(fetchUrls, 10000) // Refresh every 10 seconds
    return () => clearInterval(interval)
  }, [])

  const fetchUrls = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/urls`)
      setUrls(response.data)
      setLoading(false)
      setError('')
    } catch (err) {
      console.error('Error fetching URLs:', err)
      setError('Failed to load URLs. Make sure the backend is running.')
      setLoading(false)
    }
  }

  const addUrl = async (e) => {
    e.preventDefault()
    
    if (!newUrl.trim()) {
      setError('Please enter a URL')
      return
    }

    try {
      setError('')
      setSuccess('')
      
      await axios.post(`${API_URL}/api/urls`, {
        url: newUrl
      })
      
      setSuccess(`URL added successfully! First check will run shortly.`)
      setNewUrl('')
      await fetchUrls() // Refresh the list
      
      // Clear success message after 5 seconds
      setTimeout(() => setSuccess(''), 5000)
    } catch (err) {
      if (err.response?.status === 400) {
        setError('This URL is already being monitored')
      } else {
        setError('Failed to add URL: ' + (err.response?.data?.detail || err.message))
      }
    }
  }

  const deleteUrl = async (id) => {
    if (!window.confirm('Are you sure you want to delete this URL?')) {
      return
    }

    try {
      await axios.delete(`${API_URL}/api/urls/${id}`)
      setSuccess('URL deleted successfully')
      await fetchUrls()
      setTimeout(() => setSuccess(''), 5000)
    } catch (err) {
      setError('Failed to delete URL: ' + err.message)
    }
  }

  const formatTime = (timestamp) => {
    if (!timestamp) return 'Never'
    const date = new Date(timestamp)
    return date.toLocaleString()
  }

  const getStatusBadgeClass = (status) => {
    if (!status) return 'pending'
    return status.toUpperCase() === 'UP' ? 'up' : 'down'
  }

  return (
    <div className="container">
      <header>
        <h1>🚀 Uptime Monitor</h1>
        <p>Real-time website availability tracking</p>
      </header>

      <div className="add-url-section">
        <h2>Add URL to Monitor</h2>
        
        {error && <div className="error-message">{error}</div>}
        {success && <div className="success-message">{success}</div>}
        
        <form onSubmit={addUrl}>
          <div className="form-group">
            <input
              type="url"
              placeholder="https://example.com"
              value={newUrl}
              onChange={(e) => setNewUrl(e.target.value)}
              required
            />
            <button type="submit">Add URL</button>
          </div>
        </form>
        <p className="info-text">✓ URLs are checked every 60 seconds automatically</p>
      </div>

      {loading ? (
        <div className="loading">
          <div className="spinner"></div>
          <p>Loading...</p>
        </div>
      ) : urls.length === 0 ? (
        <div className="no-urls">
          <p>No URLs being monitored yet. Add one above to get started!</p>
        </div>
      ) : (
        <table className="status-table">
          <thead>
            <tr>
              <th>URL</th>
              <th>Status</th>
              <th>Response Time</th>
              <th>Last Checked</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {urls.map((url) => (
              <tr key={url.id}>
                <td>
                  <a href={url.url} target="_blank" rel="noopener noreferrer">
                    {url.url}
                  </a>
                </td>
                <td>
                  <span className={`status-badge ${getStatusBadgeClass(url.status)}`}>
                    {url.status || 'PENDING'}
                  </span>
                </td>
                <td>
                  {url.response_time !== null ? (
                    <span className="response-time">{url.response_time.toFixed(2)}ms</span>
                  ) : (
                    <span className="response-time">—</span>
                  )}
                </td>
                <td>
                  <span className="last-checked">
                    {formatTime(url.last_checked)}
                  </span>
                </td>
                <td>
                  <button
                    className="delete-btn"
                    onClick={() => deleteUrl(url.id)}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}

export default App
