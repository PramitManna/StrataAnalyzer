import { useState } from 'react'
import './App.css'

function App() {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [uploadSuccess, setUploadSuccess] = useState(false)
  const [query, setQuery] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0]
    if (selectedFile && selectedFile.type === 'application/pdf') {
      setFile(selectedFile)
      setUploadSuccess(false)
    } else {
      alert('Please select a PDF file')
    }
  }

  const handleUpload = async () => {
    if (!file) {
      alert('Please select a PDF file first')
      return
    }

    setUploading(true)
    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch('http://localhost:8000/uploadPDF', {
        method: 'POST',
        body: formData,
      })

      if (response.ok) {
        const data = await response.json()
        setUploadSuccess(true)
        setMessages([{ type: 'system', text: `✅ ${data.message}` }])
      } else {
        const error = await response.json()
        alert(`Upload failed: ${error.detail}`)
      }
    } catch (error) {
      alert(`Error: ${error.message}`)
    } finally {
      setUploading(false)
    }
  }

  const handleQuery = async (e) => {
    e.preventDefault()
    if (!query.trim()) return
    if (!uploadSuccess) {
      alert('Please upload a PDF first')
      return
    }

    const userMessage = { type: 'user', text: query }
    setMessages(prev => [...prev, userMessage])
    setQuery('')
    setLoading(true)

    try {
      const response = await fetch('http://localhost:8000/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
      })

      if (response.ok) {
        const data = await response.json()
        setMessages(prev => [...prev, { type: 'assistant', text: data.answer }])
      } else {
        const error = await response.json()
        setMessages(prev => [...prev, { type: 'error', text: `Error: ${error.detail}` }])
      }
    } catch (error) {
      setMessages(prev => [...prev, { type: 'error', text: `Error: ${error.message}` }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <h1>📄 Multi-Modal RAG Pipeline</h1>
      
      {/* Upload Section */}
      <div className="upload-section">
        <h2>Upload PDF</h2>
        <div className="upload-controls">
          <input 
            type="file" 
            accept=".pdf" 
            onChange={handleFileChange}
            disabled={uploading}
          />
          <button 
            onClick={handleUpload} 
            disabled={!file || uploading}
            className="upload-btn"
          >
            {uploading ? 'Uploading...' : 'Upload & Process'}
          </button>
        </div>
        {file && <p className="file-info">Selected: {file.name}</p>}
      </div>

      {/* Chat Section */}
      <div className="chat-section">
        <h2>Query Your Document</h2>
        <div className="messages">
          {messages.length === 0 && (
            <p className="placeholder">Upload a PDF and start asking questions...</p>
          )}
          {messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.type} text-black` }>
              <strong>{msg.type === 'user' ? 'You: ' : msg.type === 'assistant' ? 'AI: ' : ''}</strong>
              {msg.text}
            </div>
          ))}
          {loading && <div className="message loading">AI is thinking...</div>}
        </div>
        
        <form onSubmit={handleQuery} className="query-form">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask a question about your document..."
            disabled={loading || !uploadSuccess}
          />
          <button type="submit" disabled={loading || !uploadSuccess}>
            Send
          </button>
        </form>
      </div>
    </div>
  )
}

export default App
