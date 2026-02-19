import { useState, useEffect } from 'react'
import { BarChart3, Download, RefreshCw } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { analyticsAPI, tasksAPI } from '@/lib/api'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
} from 'recharts'

const COLORS = ['#22c55e', '#eab308', '#f97316', '#ef4444', '#3b82f6']

export default function Analytics() {
  const [heatmap, setHeatmap] = useState([])
  const [staffLoad, setStaffLoad] = useState([])
  const [liquidityRisk, setLiquidityRisk] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadAnalytics()
  }, [])

  const loadAnalytics = async () => {
    setLoading(true)
    try {
      // First sync tasks to DuckDB
      try {
        await tasksAPI.syncAnalytics()
      } catch (e) {
        console.log('Sync may have failed, continuing...')
      }

      const [heatmapRes, staffRes, riskRes] = await Promise.all([
        analyticsAPI.heatmap(30),
        analyticsAPI.staffLoad(),
        analyticsAPI.liquidityRisk(),
      ])

      setHeatmap(heatmapRes.data)
      setStaffLoad(staffRes.data)
      setLiquidityRisk(riskRes.data)
    } catch (error) {
      console.error('Failed to load analytics:', error)
    } finally {
      setLoading(false)
    }
  }

  const exportToCSV = () => {
    const data = [
      ['Staff Workload'],
      ['Staff Name', 'Total Tasks', 'Completed', 'Pending', 'Overdue'],
      ...staffLoad.map(s => [s.staff_name, s.total_tasks, s.completed_tasks, s.pending_tasks, s.overdue_tasks]),
      [],
      ['Liquidity Risk'],
      ['Month', 'Penalty Amount', 'Task Count'],
      ...liquidityRisk.map(r => [r.month, r.penalty_amount, r.task_count]),
    ]

    const csv = data.map(row => row.join(',')).join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'analytics_export.csv'
    a.click()
    window.URL.revokeObjectURL(url)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Analytics</h1>
          <p className="text-muted-foreground mt-1">
            View compliance analytics and insights
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={loadAnalytics}>
            <RefreshCw className="mr-2 h-4 w-4" />
            Refresh
          </Button>
          <Button variant="outline" onClick={exportToCSV}>
            <Download className="mr-2 h-4 w-4" />
            Export CSV
          </Button>
        </div>
      </div>

      {/* Staff Load Chart */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Staff Workload Distribution</CardTitle>
            <CardDescription>Tasks assigned to each team member</CardDescription>
          </CardHeader>
          <CardContent>
            {staffLoad.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={staffLoad}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="staff_name" tick={{ fontSize: 11 }} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="total_tasks" fill="#3b82f6" name="Total" />
                  <Bar dataKey="completed_tasks" fill="#22c55e" name="Completed" />
                  <Bar dataKey="pending_tasks" fill="#eab308" name="Pending" />
                  <Bar dataKey="overdue_tasks" fill="#ef4444" name="Overdue" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-[300px] text-muted-foreground">
                No data available
              </div>
            )}
          </CardContent>
        </Card>

        {/* Liquidity Risk Chart */}
        <Card>
          <CardHeader>
            <CardTitle>Liquidity & Risk</CardTitle>
            <CardDescription>Potential penalties for upcoming deadlines</CardDescription>
          </CardHeader>
          <CardContent>
            {liquidityRisk.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={liquidityRisk}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" />
                  <Tooltip />
                  <Line yAxisId="left" type="monotone" dataKey="penalty_amount" stroke="#ef4444" name="Penalty (₹)" />
                  <Line yAxisId="right" type="monotone" dataKey="task_count" stroke="#3b82f6" name="Tasks" />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-[300px] text-muted-foreground">
                No data available
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Heatmap */}
      <Card>
        <CardHeader>
          <CardTitle>Task Completion Heatmap</CardTitle>
          <CardDescription>Task completion status over the last 30 days</CardDescription>
        </CardHeader>
        <CardContent>
          {heatmap.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={heatmap}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="completed" stackId="a" fill="#22c55e" name="Completed" />
                <Bar dataKey="pending" stackId="a" fill="#3b82f6" name="Pending" />
                <Bar dataKey="overdue" stackId="a" fill="#ef4444" name="Overdue" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-muted-foreground">
              No data available
            </div>
          )}
        </CardContent>
      </Card>

      {/* Summary Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Staff</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{staffLoad.length}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Pending Tasks</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {staffLoad.reduce((sum, s) => sum + s.pending_tasks, 0)}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Potential Penalties</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-500">
              ₹{liquidityRisk.reduce((sum, r) => sum + r.penalty_amount, 0).toLocaleString()}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
