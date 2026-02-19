import { useState, useEffect } from 'react'
import { Settings as SettingsIcon, Moon, Sun, Palette, Mail, Save } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { settingsAPI } from '@/lib/api'
import { useAuth } from '@/hooks/useAuth'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

const colors = [
  { name: 'Sky Blue', value: '#0ea5e9' },
  { name: 'Ocean Blue', value: '#0284c7' },
  { name: 'Emerald', value: '#10b981' },
  { name: 'Purple', value: '#8b5cf6' },
  { name: 'Rose', value: '#f43f5e' },
  { name: 'Orange', value: '#f97316' },
]

export default function Settings() {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [smtpConfig, setSmtpConfig] = useState({
    smtp_host: 'smtp.gmail.com',
    smtp_port: '587',
    smtp_user: '',
    smtp_password: '',
  })
  const { theme, toggleTheme } = useAuth()

  useEffect(() => {
    loadSettings()
  }, [])

  const loadSettings = async () => {
    try {
      const response = await settingsAPI.get()
      setSettings(response.data)
    } catch (error) {
      console.error('Failed to load settings:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleSaveTheme = async () => {
    setSaving(true)
    try {
      await settingsAPI.update({ theme })
      loadSettings()
    } catch (error) {
      console.error('Failed to save settings:', error)
    } finally {
      setSaving(false)
    }
  }

  const handleSaveSMTP = async () => {
    setSaving(true)
    try {
      await settingsAPI.configureSMTP({
        smtp_host: smtpConfig.smtp_host,
        smtp_port: parseInt(smtpConfig.smtp_port),
        smtp_user: smtpConfig.smtp_user,
        smtp_password: smtpConfig.smtp_password,
      })
      loadSettings()
      alert('SMTP configuration saved successfully!')
    } catch (error) {
      console.error('Failed to save SMTP:', error)
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Settings</h1>
        <p className="text-muted-foreground mt-1">
          Manage your account preferences
        </p>
      </div>

      {/* Appearance */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Palette className="h-5 w-5" />
            Appearance
          </CardTitle>
          <CardDescription>
            Customize the look and feel of the application
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Theme Toggle */}
          <div className="flex items-center justify-between">
            <div>
              <Label>Theme</Label>
              <p className="text-sm text-muted-foreground">
                Switch between light and dark mode
              </p>
            </div>
            <Button variant="outline" onClick={toggleTheme}>
              {theme === 'dark' ? (
                <>
                  <Sun className="mr-2 h-4 w-4" />
                  Light Mode
                </>
              ) : (
                <>
                  <Moon className="mr-2 h-4 w-4" />
                  Dark Mode
                </>
              )}
            </Button>
          </div>

          {/* Primary Color */}
          <div>
            <Label>Primary Color</Label>
            <p className="text-sm text-muted-foreground mb-3">
              Choose your brand color
            </p>
            <div className="flex gap-2">
              {colors.map((color) => (
                <button
                  key={color.value}
                  className="h-10 w-10 rounded-full border-2 transition-all hover:scale-110"
                  style={{ backgroundColor: color.value }}
                  title={color.name}
                />
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* SMTP Configuration */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Mail className="h-5 w-5" />
            Email Configuration
          </CardTitle>
          <CardDescription>
            Configure SMTP settings for sending email reminders
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-2 p-3 bg-muted rounded-lg">
            <div className="h-2 w-2 rounded-full bg-green-500" />
            <span className="text-sm">
              SMTP is {settings?.smtp_configured ? 'configured' : 'not configured'}
            </span>
          </div>

          <div className="grid gap-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="smtp_host">SMTP Host</Label>
                <Input
                  id="smtp_host"
                  value={smtpConfig.smtp_host}
                  onChange={(e) =>
                    setSmtpConfig({ ...smtpConfig, smtp_host: e.target.value })
                  }
                  placeholder="smtp.gmail.com"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="smtp_port">SMTP Port</Label>
                <Input
                  id="smtp_port"
                  value={smtpConfig.smtp_port}
                  onChange={(e) =>
                    setSmtpConfig({ ...smtpConfig, smtp_port: e.target.value })
                  }
                  placeholder="587"
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="smtp_user">Email Address</Label>
              <Input
                id="smtp_user"
                type="email"
                value={smtpConfig.smtp_user}
                onChange={(e) =>
                  setSmtpConfig({ ...smtpConfig, smtp_user: e.target.value })
                }
                placeholder="your-email@gmail.com"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="smtp_password">App Password</Label>
              <Input
                id="smtp_password"
                type="password"
                value={smtpConfig.smtp_password}
                onChange={(e) =>
                  setSmtpConfig({ ...smtpConfig, smtp_password: e.target.value })
                }
                placeholder="Your app password"
              />
              <p className="text-xs text-muted-foreground">
                For Gmail, use an App Password. Enable 2FA and generate one at myaccount.google.com
              </p>
            </div>
          </div>

          <Button onClick={handleSaveSMTP} disabled={saving}>
            <Save className="mr-2 h-4 w-4" />
            {saving ? 'Saving...' : 'Save SMTP Configuration'}
          </Button>
        </CardContent>
      </Card>

      {/* About */}
      <Card>
        <CardHeader>
          <CardTitle>About</CardTitle>
          <CardDescription>
            Compliance Operations Platform
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-2 text-sm text-muted-foreground">
            <p>Version 1.0.0</p>
            <p>A production-ready platform for managing compliance operations for Indian CA/CS firms.</p>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
