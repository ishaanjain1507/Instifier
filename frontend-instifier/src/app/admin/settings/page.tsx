'use client';

import { useEffect, useState } from 'react';

interface NotificationConfig {
  admin_email: string;
  email_username: string;
  email_password: string;
  smtp_server: string;
  smtp_port: string;
  whatsapp_token: string;
  whatsapp_phone_id: string;
  admin_whatsapp_number: string;
}

interface NotificationStatus {
  email_notifications: {
    configured: boolean;
    admin_email: string;
    smtp_server: string;
    smtp_port: string;
  };
  whatsapp_notifications: {
    configured: boolean;
    admin_number: string;
  };
}

export default function AdminSettingsPage() {
  const [status, setStatus] = useState<NotificationStatus | null>(null);
  const [config, setConfig] = useState<NotificationConfig>({
    admin_email: '',
    email_username: '',
    email_password: '',
    smtp_server: 'smtp.gmail.com',
    smtp_port: '587',
    whatsapp_token: '',
    whatsapp_phone_id: '',
    admin_whatsapp_number: ''
  });
  
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [message, setMessage] = useState<{type: 'success' | 'error', text: string} | null>(null);
  const [showPasswords, setShowPasswords] = useState(false);
  const [activeTab, setActiveTab] = useState<'email' | 'whatsapp'>('email');

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  const fetchStatus = async () => {
    const token = localStorage.getItem('token');
    try {
      const res = await fetch(`${base}/admin/notification-status`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (res.ok) {
        setStatus(data);
        // Pre-fill form with existing values
        setConfig(prev => ({
          ...prev,
          admin_email: data.email_notifications.admin_email || '',
          smtp_server: data.email_notifications.smtp_server || 'smtp.gmail.com',
          smtp_port: data.email_notifications.smtp_port || '587',
          admin_whatsapp_number: data.whatsapp_notifications.admin_number || ''
        }));
      }
    } catch (err) {
      setMessage({type: 'error', text: 'Failed to load current settings'});
    } finally {
      setLoading(false);
    }
  };

  const saveSettings = async () => {
    setSaving(true);
    setMessage(null);
    const token = localStorage.getItem('token');
    
    try {
      const res = await fetch(`${base}/admin/update-notification-settings`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(config)
      });
      
      const data = await res.json();
      if (res.ok) {
        setMessage({type: 'success', text: 'Settings saved successfully! Please restart the server for changes to take effect.'});
        fetchStatus(); // Refresh status
      } else {
        setMessage({type: 'error', text: data.detail || 'Failed to save settings'});
      }
    } catch (err) {
      setMessage({type: 'error', text: 'Network error while saving settings'});
    } finally {
      setSaving(false);
    }
  };

  const testNotifications = async () => {
    setTesting(true);
    setMessage(null);
    const token = localStorage.getItem('token');
    
    try {
      const res = await fetch(`${base}/admin/test-notifications`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (res.ok) {
        setMessage({type: 'success', text: 'Test notifications sent! Check your email and WhatsApp.'});
      } else {
        setMessage({type: 'error', text: data.detail || 'Test failed'});
      }
    } catch (err) {
      setMessage({type: 'error', text: 'Failed to send test notifications'});
    } finally {
      setTesting(false);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, []);

  if (loading) {
    return (
      <main className="min-h-screen bg-gradient-to-br from-blue-50 to-cyan-100 py-8">
        <div className="container mx-auto px-4 max-w-4xl">
          <div className="bg-white/80 rounded-2xl shadow-xl p-8 text-center">
            <div className="text-blue-700">Loading settings...</div>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-cyan-100 py-8">
      <div className="container mx-auto px-4 max-w-4xl">
        <div className="bg-white/80 rounded-2xl shadow-xl p-8">
          <div className="flex justify-between items-center mb-8">
            <h1 className="text-3xl font-bold text-blue-900">Notification Setup</h1>
            <a
              href="/admin"
              className="text-blue-600 hover:text-blue-800 font-medium"
            >
              ← Back to Dashboard
            </a>
          </div>

          {/* Message Display */}
          {message && (
            <div className={`mb-6 p-4 rounded-lg ${
              message.type === 'success' 
                ? 'bg-green-100 border border-green-300 text-green-800' 
                : 'bg-red-100 border border-red-300 text-red-800'
            }`}>
              {message.text}
            </div>
          )}

          {/* Status Overview */}
          <div className="mb-8 p-6 bg-gray-50 rounded-lg">
            <h2 className="text-xl font-semibold mb-4">Current Status</h2>
            <div className="grid md:grid-cols-2 gap-4">
              <div className="flex items-center gap-3">
                <span className={`w-3 h-3 rounded-full ${
                  status?.email_notifications.configured ? 'bg-green-500' : 'bg-red-500'
                }`}></span>
                <span>Email Notifications: {status?.email_notifications.configured ? 'Active' : 'Not Configured'}</span>
              </div>
              <div className="flex items-center gap-3">
                <span className={`w-3 h-3 rounded-full ${
                  status?.whatsapp_notifications.configured ? 'bg-green-500' : 'bg-yellow-500'
                }`}></span>
                <span>WhatsApp: {status?.whatsapp_notifications.configured ? 'Active' : 'Optional'}</span>
              </div>
            </div>
          </div>

          {/* Tab Navigation */}
          <div className="flex mb-6 border-b">
            <button
              onClick={() => setActiveTab('email')}
              className={`px-6 py-3 font-medium border-b-2 transition-colors ${
                activeTab === 'email'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              📧 Email Setup
            </button>
            <button
              onClick={() => setActiveTab('whatsapp')}
              className={`px-6 py-3 font-medium border-b-2 transition-colors ${
                activeTab === 'whatsapp'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              📱 WhatsApp Setup (Optional)
            </button>
          </div>

          {/* Email Configuration */}
          {activeTab === 'email' && (
            <div className="space-y-6">
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
                <h3 className="font-semibold text-blue-800 mb-2">📧 Email Notifications Setup</h3>
                <p className="text-blue-700 text-sm">
                  Get instant email alerts when new users register or orders are placed. We recommend using Gmail for easy setup.
                </p>
              </div>

              <div className="grid md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Admin Email (where you'll receive notifications)
                  </label>
                  <input
                    type="email"
                    value={config.admin_email}
                    onChange={(e) => setConfig({...config, admin_email: e.target.value})}
                    placeholder="admin@yourcompany.com"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Your Gmail Address
                  </label>
                  <input
                    type="email"
                    value={config.email_username}
                    onChange={(e) => setConfig({...config, email_username: e.target.value})}
                    placeholder="your-email@gmail.com"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Gmail App Password
                    <a 
                      href="https://support.google.com/accounts/answer/185833"
                      target="_blank"
                      className="text-blue-500 text-xs ml-2 hover:underline"
                    >
                      How to get this?
                    </a>
                  </label>
                  <div className="relative">
                    <input
                      type={showPasswords ? "text" : "password"}
                      value={config.email_password}
                      onChange={(e) => setConfig({...config, email_password: e.target.value})}
                      placeholder="16-character app password"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPasswords(!showPasswords)}
                      className="absolute right-3 top-2 text-gray-500 hover:text-gray-700"
                    >
                      {showPasswords ? '🙈' : '👁️'}
                    </button>
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    SMTP Server
                  </label>
                  <select
                    value={config.smtp_server}
                    onChange={(e) => setConfig({...config, smtp_server: e.target.value})}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  >
                    <option value="smtp.gmail.com">Gmail (smtp.gmail.com)</option>
                    <option value="smtp-mail.outlook.com">Outlook (smtp-mail.outlook.com)</option>
                    <option value="smtp.mail.yahoo.com">Yahoo (smtp.mail.yahoo.com)</option>
                  </select>
                </div>
              </div>

              {/* Gmail Setup Instructions */}
              <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                <h4 className="font-semibold text-yellow-800 mb-2">📝 Gmail Setup Instructions:</h4>
                <ol className="text-sm text-yellow-700 space-y-1 list-decimal list-inside">
                  <li>Go to your Google Account settings</li>
                  <li>Enable 2-Step Verification if not already enabled</li>
                  <li>Go to Security → 2-Step Verification → App passwords</li>
                  <li>Generate a new app password for "Mail"</li>
                  <li>Copy the 16-character password and paste it above</li>
                </ol>
              </div>
            </div>
          )}

          {/* WhatsApp Configuration */}
          {activeTab === 'whatsapp' && (
            <div className="space-y-6">
              <div className="bg-green-50 border border-green-200 rounded-lg p-4 mb-6">
                <h3 className="font-semibold text-green-800 mb-2">📱 WhatsApp Business API (Optional)</h3>
                <p className="text-green-700 text-sm">
                  Get instant WhatsApp notifications on your phone. This requires a WhatsApp Business API account and may have costs.
                </p>
              </div>

              <div className="grid md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    WhatsApp Access Token
                  </label>
                  <input
                    type={showPasswords ? "text" : "password"}
                    value={config.whatsapp_token}
                    onChange={(e) => setConfig({...config, whatsapp_token: e.target.value})}
                    placeholder="Your WhatsApp Business API token"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Phone Number ID
                  </label>
                  <input
                    type="text"
                    value={config.whatsapp_phone_id}
                    onChange={(e) => setConfig({...config, whatsapp_phone_id: e.target.value})}
                    placeholder="Your phone number ID"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>

                <div className="md:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Your WhatsApp Number (with country code)
                  </label>
                  <input
                    type="text"
                    value={config.admin_whatsapp_number}
                    onChange={(e) => setConfig({...config, admin_whatsapp_number: e.target.value})}
                    placeholder="+1234567890"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
              </div>

              {/* WhatsApp Setup Instructions */}
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                <h4 className="font-semibold text-blue-800 mb-2">📝 WhatsApp Business API Setup:</h4>
                <ol className="text-sm text-blue-700 space-y-1 list-decimal list-inside">
                  <li>Create a Facebook Developer account at developers.facebook.com</li>
                  <li>Create a new app and add WhatsApp Business API</li>
                  <li>Get your access token and phone number ID from the dashboard</li>
                  <li>Add your WhatsApp number (include country code, e.g., +1234567890)</li>
                  <li>Note: This may require business verification and has usage costs</li>
                </ol>
                <p className="text-xs text-blue-600 mt-2">
                  💡 Tip: You can skip WhatsApp setup and use email notifications only
                </p>
              </div>
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex flex-wrap gap-4 mt-8 pt-6 border-t">
            <button
              onClick={saveSettings}
              disabled={saving}
              className="bg-blue-600 hover:bg-blue-700 disabled:bg-blue-300 text-white px-6 py-3 rounded-lg font-medium transition-colors"
            >
              {saving ? 'Saving...' : 'Save Settings'}
            </button>

            <button
              onClick={testNotifications}
              disabled={testing || !status?.email_notifications.configured}
              className="bg-green-600 hover:bg-green-700 disabled:bg-gray-300 text-white px-6 py-3 rounded-lg font-medium transition-colors"
            >
              {testing ? 'Testing...' : 'Send Test Notifications'}
            </button>

            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="showPasswords"
                checked={showPasswords}
                onChange={(e) => setShowPasswords(e.target.checked)}
                className="rounded"
              />
              <label htmlFor="showPasswords" className="text-sm text-gray-600">
                Show passwords
              </label>
            </div>
          </div>

          {/* Help Section */}
          <div className="mt-8 p-4 bg-gray-50 rounded-lg">
            <h3 className="font-semibold text-gray-800 mb-2">❓ Need Help?</h3>
            <div className="text-sm text-gray-600 space-y-1">
              <p>• Email notifications are required and free</p>
              <p>• WhatsApp notifications are optional and may have costs</p>
              <p>• Test notifications to verify your setup</p>
              <p>• Settings require server restart to take full effect</p>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
