import { useState, useRef } from 'react'
import './App.css'

function App() {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [uploadSuccess, setUploadSuccess] = useState(false)
  const [query, setQuery] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [structuredInsights, setStructuredInsights] = useState(null)
  const [activeTab, setActiveTab] = useState('chat') // 'chat' or 'insights'
  const [exportingPDF, setExportingPDF] = useState(false)
  const reportRef = useRef(null)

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
        const cacheStatus = data.cached ? '[CACHED] ' : ''
        setMessages([{ type: 'system', text: `${cacheStatus}${data.message}` }])
        
        // Automatically trigger structured analysis
        handleAnalyze()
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

  const handleAnalyze = async () => {
    setAnalyzing(true)
    setActiveTab('insights')
    
    try {
      const response = await fetch('http://localhost:8000/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      })

      if (response.ok) {
        const data = await response.json()
        setStructuredInsights(data)
      } else {
        const error = await response.json()
        alert(`Analysis failed: ${error.detail}`)
      }
    } catch (error) {
      alert(`Error: ${error.message}`)
    } finally {
      setAnalyzing(false)
    }
  }

  const handleExportPDF = async () => {
    if (!structuredInsights) return;
    
    setExportingPDF(true);
    try {
      const html2canvas = (await import('html2canvas')).default;
      const { jsPDF } = await import('jspdf');
      
      const element = reportRef.current;
      
      // Store original styles
      const originalMaxHeight = element.style.maxHeight;
      const originalOverflow = element.style.overflow;
      const originalHeight = element.style.height;
      
      // Remove scroll constraints
      element.style.maxHeight = 'none';
      element.style.overflow = 'visible';
      element.style.height = 'auto';
      
      // Wait a bit for layout to settle
      await new Promise(resolve => setTimeout(resolve, 100));
      
      // Capture the content
      const canvas = await html2canvas(element, {
        scale: 2,
        useCORS: true,
        allowTaint: true,
        backgroundColor: '#ffffff',
        logging: false,
        windowWidth: element.scrollWidth,
        windowHeight: element.scrollHeight
      });
      
      // Restore original styles
      element.style.maxHeight = originalMaxHeight;
      element.style.overflow = originalOverflow;
      element.style.height = originalHeight;
      
      const imgData = canvas.toDataURL('image/jpeg', 0.95);
      const pdf = new jsPDF({
        orientation: 'portrait',
        unit: 'mm',
        format: 'a4'
      });
      
      const pageWidth = pdf.internal.pageSize.getWidth();
      const pageHeight = pdf.internal.pageSize.getHeight();
      const imgWidth = pageWidth - 20; // 10mm margin on each side
      const imgHeight = (canvas.height * imgWidth) / canvas.width;
      
      let heightLeft = imgHeight;
      let position = 10; // 10mm top margin
      
      // Add first page
      pdf.addImage(imgData, 'JPEG', 10, position, imgWidth, imgHeight);
      heightLeft -= (pageHeight - 20); // Subtract page height minus margins
      
      // Add additional pages if needed
      while (heightLeft > 0) {
        position = heightLeft - imgHeight + 10;
        pdf.addPage();
        pdf.addImage(imgData, 'JPEG', 10, position, imgWidth, imgHeight);
        heightLeft -= (pageHeight - 20);
      }
      
      pdf.save(`strata-analysis-report-${new Date().toISOString().split('T')[0]}.pdf`);
      
    } catch (error) {
      console.error('PDF Export Error:', error);
      alert('Error exporting PDF: ' + error.message);
    } finally {
      setExportingPDF(false);
    }
  };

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
      <header className="app-header">
        <div className="header-content">
          <h1>Strata Document Analyzer</h1>
          <p className="header-subtitle">Intelligent Analysis & Insights Platform</p>
        </div>
      </header>
      
      {/* Upload Section */}
      <div className="upload-section">
        <h2>Upload Strata Document (PDF)</h2>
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
            {uploading ? 'Processing...' : 'Upload & Analyze'}
          </button>
        </div>
        {file && <p className="file-info">Selected: {file.name}</p>}
      </div>

      {/* Tabs */}
      {uploadSuccess && (
        <div className="tabs">
          <button 
            className={activeTab === 'insights' ? 'tab active' : 'tab'}
            onClick={() => setActiveTab('insights')}
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
              <path d="M1 11a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v3a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1v-3zm5-4a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v7a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V7zm5-5a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-2a1 1 0 0 1-1-1V2z"/>
            </svg>
            Structured Insights
          </button>
          <button 
            className={activeTab === 'chat' ? 'tab active' : 'tab'}
            onClick={() => setActiveTab('chat')}
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
              <path d="M2.678 11.894a1 1 0 0 1 .287.801 10.97 10.97 0 0 1-.398 2c1.395-.323 2.247-.697 2.634-.893a1 1 0 0 1 .71-.074A8.06 8.06 0 0 0 8 14c3.996 0 7-2.807 7-6 0-3.192-3.004-6-7-6S1 4.808 1 8c0 1.468.617 2.83 1.678 3.894zm-.493 3.905a21.682 21.682 0 0 1-.713.129c-.2.032-.352-.176-.273-.362a9.68 9.68 0 0 0 .244-.637l.003-.01c.248-.72.45-1.548.524-2.319C.743 11.37 0 9.76 0 8c0-3.866 3.582-7 8-7s8 3.134 8 7-3.582 7-8 7a9.06 9.06 0 0 1-2.347-.306c-.52.263-1.639.742-3.468 1.105z"/>
            </svg>
            Ask Questions
          </button>
        </div>
      )}

      {/* Structured Insights Section */}
      {activeTab === 'insights' && uploadSuccess && (
        <div className="insights-section">
          {analyzing ? (
            <div className="analyzing">
              <div className="spinner"></div>
              <h2>Analyzing Document</h2>
              <p>Extracting insights across all categories. This may take a moment.</p>
            </div>
          ) : structuredInsights ? (
            <div>
              <div className="insights-header">
                <h2>Analysis Report</h2>
                <button 
                  onClick={handleExportPDF} 
                  disabled={exportingPDF}
                  className="export-btn"
                >
                  <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
                    <path d="M.5 9.9a.5.5 0 0 1 .5.5v2.5a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-2.5a.5.5 0 0 1 1 0v2.5a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2v-2.5a.5.5 0 0 1 .5-.5z"/>
                    <path d="M7.646 11.854a.5.5 0 0 0 .708 0l3-3a.5.5 0 0 0-.708-.708L8.5 10.293V1.5a.5.5 0 0 0-1 0v8.793L5.354 8.146a.5.5 0 1 0-.708.708l3 3z"/>
                  </svg>
                  {exportingPDF ? 'Exporting...' : 'Export PDF'}
                </button>
              </div>
              
              <div ref={reportRef} className="insights-content">
              <div className="insights-summary">
                <h3>Analysis Summary</h3>
                <div className="summary-grid">
                  <div className="summary-item">
                    <span className="summary-label">Categories Analyzed</span>
                    <span className="summary-value">{structuredInsights.summary?.total_categories || 0}</span>
                  </div>
                  <div className="summary-item">
                    <span className="summary-label">Questions Processed</span>
                    <span className="summary-value">{structuredInsights.summary?.total_questions || 0}</span>
                  </div>
                  <div className="summary-item">
                    <span className="summary-label">Generated On</span>
                    <span className="summary-value">{new Date().toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })}</span>
                  </div>
                </div>
              </div>

              {Object.entries(structuredInsights.categories || {}).map(([category, data]) => (
                <div key={category} className="category-card">
                  <h3 className="category-title">
                    {category.replace(/_/g, ' ').toUpperCase()}
                  </h3>
                  
                  {data.insights && data.insights.length > 0 ? (
                    <div className="insights-list">
                      {data.insights.map((insight, idx) => {
                        // Parse the raw_answer if it exists and is a JSON string
                        let parsedAnswer = null;
                        let displayAnswer = insight.answer;
                        let hasInfo = true;
                        
                        if (insight.answer && typeof insight.answer === 'object') {
                          if (insight.answer.raw_answer) {
                            // Try to parse raw_answer if it's a string
                            const rawAnswer = insight.answer.raw_answer;
                            
                            // Clean up the raw answer - remove markdown code blocks
                            let cleanedAnswer = rawAnswer;
                            if (typeof rawAnswer === 'string') {
                              cleanedAnswer = rawAnswer.replace(/```json\s*/g, '').replace(/```\s*/g, '').trim();
                              
                              // Check if answer indicates no information found
                              if (cleanedAnswer.includes('null') || 
                                  cleanedAnswer.toLowerCase().includes('not mentioned') ||
                                  cleanedAnswer.toLowerCase().includes('no information') ||
                                  cleanedAnswer.toLowerCase().includes('not available') ||
                                  cleanedAnswer.includes('"confidence_score": 0')) {
                                hasInfo = false;
                                displayAnswer = cleanedAnswer;
                              } else {
                                // Try to parse as JSON for structured display
                                try {
                                  parsedAnswer = JSON.parse(cleanedAnswer);
                                } catch {
                                  displayAnswer = cleanedAnswer;
                                }
                              }
                            }
                          } else {
                            // Direct object - use it as parsed answer
                            parsedAnswer = insight.answer;
                          }
                        } else if (typeof insight.answer === 'string') {
                          // Clean up string answers
                          let cleanedAnswer = insight.answer.replace(/```json\s*/g, '').replace(/```\s*/g, '').trim();
                          displayAnswer = cleanedAnswer;
                          
                          // Try to parse as JSON
                          try {
                            parsedAnswer = JSON.parse(cleanedAnswer);
                          } catch {
                            // Not JSON, keep as string
                          }
                          
                          if (cleanedAnswer.toLowerCase().includes('not mentioned') ||
                              cleanedAnswer.toLowerCase().includes('no information') ||
                              cleanedAnswer.toLowerCase().includes('not available')) {
                            hasInfo = false;
                          }
                        }
                        
                        return (
                          <div key={idx} className="insight-item">
                            <div className="question">
                              <strong>Q:</strong> {insight.question}
                            </div>
                            <div className={`answer ${hasInfo ? 'has-info' : 'no-info'}`}>
                              <strong>A:</strong>
                              {parsedAnswer ? (
                                <div className="structured-answer">
                                  {Object.entries(parsedAnswer).map(([key, value]) => {
                                    if (Array.isArray(value) && value.length > 0) {
                                      return (
                                        <div key={key} className="answer-section">
                                          <div className="answer-key">{key.replace(/_/g, ' ').toUpperCase()}:</div>
                                          <div className="answer-items">
                                            {value.map((item, itemIdx) => (
                                              <div key={itemIdx} className="answer-item-card">
                                                {typeof item === 'object' ? (
                                                  Object.entries(item).map(([itemKey, itemValue]) => (
                                                    <div key={itemKey} className="item-field">
                                                      <span className="field-label">{itemKey.replace(/_/g, ' ')}:</span>
                                                      <span className="field-value">
                                                        {itemKey === 'confidence_score' ? (
                                                          <span className={`confidence-badge confidence-${Math.round(itemValue * 100)}`}>
                                                            {(itemValue * 100).toFixed(0)}% confident
                                                          </span>
                                                        ) : (
                                                          itemValue !== null ? String(itemValue) : 'N/A'
                                                        )}
                                                      </span>
                                                    </div>
                                                  ))
                                                ) : (
                                                  <div className="field-value">{String(item)}</div>
                                                )}
                                              </div>
                                            ))}
                                          </div>
                                        </div>
                                      );
                                    } else if (typeof value === 'object' && value !== null) {
                                      return (
                                        <div key={key} className="answer-section">
                                          <div className="answer-key">{key.replace(/_/g, ' ')}:</div>
                                          <div className="answer-value">{JSON.stringify(value)}</div>
                                        </div>
                                      );
                                    } else {
                                      return (
                                        <div key={key} className="answer-section">
                                          <div className="answer-key">{key.replace(/_/g, ' ')}:</div>
                                          <div className="answer-value">{String(value)}</div>
                                        </div>
                                      );
                                    }
                                  })}
                                </div>
                              ) : (
                                <div style={{marginTop: '0.5rem', lineHeight: '1.6'}}>
                                  {displayAnswer}
                                </div>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <p className="no-data">No insights available</p>
                  )}
                </div>
              ))}
              </div>
            </div>
          ) : (
            <div className="placeholder">
              <div className="spinner"></div>
              <p>Analyzing document... Please wait.</p>
            </div>
          )}
        </div>
      )}

      {/* Chat Section */}
      {activeTab === 'chat' && uploadSuccess && (
        <div className="chat-section">
          <h2>Ask Custom Questions</h2>
          <div className="messages">
            {messages.length === 0 && (
              <p className="placeholder">Ask specific questions about your document...</p>
            )}
            {messages.map((msg, idx) => (
              <div key={idx} className={`message ${msg.type}`}>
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
              placeholder="Ask a custom question..."
              disabled={loading || !uploadSuccess}
            />
            <button type="submit" disabled={loading || !uploadSuccess}>
              Send
            </button>
          </form>
        </div>
      )}

      {!uploadSuccess && (
        <div className="welcome">
          <p>Upload a strata document to get started with comprehensive analysis</p>
        </div>
      )}
    </div>
  )
}

export default App
