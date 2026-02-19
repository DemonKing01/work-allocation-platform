import { useState, useEffect, useRef } from 'react'
import { Send, Bot, Table, BarChart3, X, Download } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { aiAPI } from '@/lib/api'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'

export default function AIChat() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [showResults, setShowResults] = useState(false)
  const [queryResult, setQueryResult] = useState(null)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    loadHistory()
  }, [])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const loadHistory = async () => {
    try {
      const response = await aiAPI.history(20)
      const history = response.data.reverse()
      setMessages(history.map(m => ({
        role: 'user',
        content: m.message,
      })))
      setMessages(prev => [...prev, ...history.map(m => ({
        role: 'assistant',
        content: m.response,
        queryResult: m.query_result,
      }))])
    } catch (error) {
      console.error('Failed to load history:', error)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!input.trim() || loading) return

    const userMessage = input.trim()
    setInput('')
    setLoading(true)

    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: userMessage }])

    try {
      const response = await aiAPI.chat(userMessage)
      const { response: aiResponse, query_result } = response.data

      // Add AI response
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: aiResponse,
        queryResult,
      }])

      // If there's query result, show it
      if (query_result && query_result.rows && query_result.rows.length > 0) {
        setQueryResult(query_result)
        setShowResults(true)
      }
    } catch (error) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error processing your request.',
      }])
    } finally {
      setLoading(false)
    }
  }

  const renderChart = () => {
    if (!queryResult?.rows || queryResult.rows.length === 0) return null

    const columns = Object.keys(queryResult.rows[0])
    const numericColumns = columns.filter(col => 
      typeof queryResult.rows[0][col] === 'number'
    )

    if (numericColumns.length === 0) return null

    const data = queryResult.rows
    const xAxisColumn = columns.find(c => !numericColumns.includes(c)) || columns[0]

    return (
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey={xAxisColumn} tick={{ fontSize: 11 }} />
          <YAxis />
          <Tooltip />
          {numericColumns.slice(0, 2).map((col, i) => (
            <Bar
              key={col}
              dataKey={col}
              fill={['#3b82f6', '#22c55e', '#eab308', '#ef4444'][i % 4]}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
    )
  }

  const exportCSV = () => {
    if (!queryResult?.rows) return

    const headers = queryResult.columns.join(',')
    const rows = queryResult.rows.map(row =>
      queryResult.columns.map(col => row[col]).join(',')
    )
    const csv = [headers, ...rows].join('\n')

    const blob = new Blob([csv], { type: 'text/csv' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'query_result.csv'
    a.click()
    window.URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-6 h-[calc(100vh-8rem)]">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">AI Chat</h1>
        <p className="text-muted-foreground mt-1">
          Ask questions about your compliance data in natural language
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3 h-full">
        {/* Chat Area */}
        <Card className="lg:col-span-2 flex flex-col">
          <CardHeader className="flex-shrink-0">
            <CardTitle className="flex items-center gap-2">
              <Bot className="h-5 w-5" />
              Compliance Assistant
            </CardTitle>
            <CardDescription>
              Try asking: "Show pending GST tasks" or "Which staff has most overdue tasks?"
            </CardDescription>
          </CardHeader>
          <CardContent className="flex-1 flex flex-col min-h-0">
            {/* Messages */}
            <div className="flex-1 overflow-y-auto space-y-4 mb-4 min-h-0">
              {messages.length === 0 && (
                <div className="text-center text-muted-foreground py-8">
                  <Bot className="h-12 w-12 mx-auto mb-4 opacity-50" />
                  <p>Start a conversation</p>
                  <p className="text-sm">Ask me about your compliance data</p>
                </div>
              )}
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[80%] rounded-lg px-4 py-2 ${
                      message.role === 'user'
                        ? 'bg-primary text-primary-foreground'
                        : 'bg-muted'
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{message.content}</p>
                  </div>
                </div>
              ))}
              {loading && (
                <div className="flex justify-start">
                  <div className="bg-muted rounded-lg px-4 py-2">
                    <div className="flex gap-1">
                      <div className="h-2 w-2 bg-muted-foreground rounded-full animate-bounce" />
                      <div className="h-2 w-2 bg-muted-foreground rounded-full animate-bounce" style={{ animationDelay: '0.1s' }} />
                      <div className="h-2 w-2 bg-muted-foreground rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} />
                    </div>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <form onSubmit={handleSubmit} className="flex gap-2">
              <Input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about your compliance data..."
                disabled={loading}
              />
              <Button type="submit" disabled={loading || !input.trim()}>
                <Send className="h-4 w-4" />
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Results Panel */}
        <Card className={showResults ? 'block' : 'hidden lg:block'}>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Query Results</CardTitle>
            <div className="flex gap-1">
              {queryResult && queryResult.rows && queryResult.rows.length > 0 && (
                <>
                  <Button variant="outline" size="sm" onClick={() => setShowResults(!showResults)}>
                    {showResults ? <X className="h-4 w-4" /> : <Table className="h-4 w-4" />}
                  </Button>
                  <Button variant="outline" size="sm" onClick={exportCSV}>
                    <Download className="h-4 w-4" />
                  </Button>
                </>
              )}
            </div>
          </CardHeader>
          <CardContent>
            {showResults && queryResult ? (
              queryResult.rows.length > 0 ? (
                <div className="space-y-4">
                  {/* Chart if applicable */}
                  {renderChart()}
                  
                  {/* Table */}
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b">
                          {queryResult.columns.map(col => (
                            <th key={col} className="px-2 py-1 text-left font-medium">
                              {col}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {queryResult.rows.slice(0, 10).map((row, i) => (
                          <tr key={i} className="border-b">
                            {queryResult.columns.map(col => (
                              <td key={col} className="px-2 py-1">
                                {row[col]}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {queryResult.rows.length > 10 && (
                      <p className="text-sm text-muted-foreground mt-2">
                        Showing 10 of {queryResult.rows.length} results
                      </p>
                    )}
                  </div>
                </div>
              ) : (
                <p className="text-muted-foreground">No results found</p>
              )
            ) : (
              <div className="text-center text-muted-foreground py-8">
                <BarChart3 className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>Query results will appear here</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
