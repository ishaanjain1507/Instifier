'use client';

import { useEffect, useState } from 'react';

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
  recommendations: string[];
}

export default function NotificationSettingsPage() {
  const [status, setStatus] = useState<NotificationStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [testing, setTesting] = useState(false);
  const [testResults, setTestResults] = useState<any>(null);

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
      } else {
        setError(data.detail || 'Failed to fetch status');
      }
    } catch (err) {
      setError('Network error');
    } finally {
      setLoading(false);
    }
  };

  const testNotifications = async () => {
    setTesting(true);
    setTestResults(null);
    const token = localStorage.getItem('token');
    
    try {
      const res = await fetch(`${base}/admin/test-notifications`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (res.ok) {
        setTestResults(data);
      } else {
        setError(data.detail || 'Test failed');
      }
    } catch (err) {
      setError('Test failed');
    } finally {
      setTesting(false);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, []);

  if (loading) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="text-blue-700">Loading notification settings...</div>
    </main>
  );

  if (error) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="text-red-600">Error: {error}</div>
    </main>
  );

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-cyan-100 py-8">
      <div className="container mx-auto px-4 max-w-4xl">
        <div className="bg-white/80 rounded-2xl shadow-xl p-8">
          <h1 className="text-3xl font-bold mb-8 text-blue-900">Notification Settings</h1>
          
          {/* Email Notifications */}
          <div className="mb-8">
            <div className="flex items-center gap-3 mb-4">
              <h2 className="text-xl font-semibold text-gray-800">Email Notifications</h2>
              <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                status?.email_notifications.configured 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-red-100 text-red-800'
              }`}>
                {status?.email_notifications.configured ? 'Configured' : 'Not Configured'}
              </span>
            </div>
            
            <div className="bg-gray-50 rounded-lg p-4 space-y-2">
              <div><strong>Admin Email:</strong> {status?.email_notifications.admin_email}</div>
              <div><strong>SMTP Server:</strong> {status?.email_notifications.smtp_server}</div>
              <div><strong>SMTP Port:</strong> {status?.email_notifications.smtp_port}</div>
            </div>
          </div>

          {/* WhatsApp Notifications */}
          <div className="mb-8">
            <div className="flex items-center gap-3 mb-4">
              <h2 className="text-xl font-semibold text-gray-800">WhatsApp Notifications</h2>
              <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                status?.whatsapp_notifications.configured 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-yellow-100 text-yellow-800'
              }`}>
                {status?.whatsapp_notifications.configured ? 'Configured' : 'Optional'}
              </span>
            </div>
            
            <div className="bg-gray-50 rounded-lg p-4">
              <div><strong>Admin Number:</strong> {status?.whatsapp_notifications.admin_number}</div>
            </div>
          </div>

          {/* Test Notifications */}
          <div className="mb-8">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">Test Notifications</h2>
            <button
              onClick={testNotifications}
              disabled={testing}
              className="bg-blue-600 hover:bg-blue-700 disabled:bg-blue-300 text-white px-6 py-3 rounded-lg font-medium transition-colors"
            >
              {testing ? 'Testing...' : 'Send Test Notifications'}
            </button>
            
            {testResults && (
              <div className="mt-4 p-4 bg-blue-50 rounded-lg">
                <h3 className="font-semibold text-blue-900 mb-2">Test Results:</h3>
                <div className="space-y-1 text-sm">
                  <div>User Registration: {testResults.results.user_registration ? '✅ Success' : '❌ Failed'}</div>
                  <div>Order Notification: {testResults.results.order_notification ? '✅ Success' : '❌ Failed'}</div>
                </div>
                <p className="text-xs text-blue-700 mt-2">{testResults.note}</p>
              </div>
            )}
          </div>

          {/* Recommendations */}
          <div className="mb-8">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">Setup Recommendations</h2>
            <ul className="list-disc list-inside space-y-2 text-gray-700">
              {status?.recommendations.map((rec, index) => (
                <li key={index}>{rec}</li>
              ))}
            </ul>
          </div>

          {/* Setup Instructions */}
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6">
            <h3 className="font-semibold text-yellow-800 mb-3">Setup Instructions</h3>
            <div className="text-sm text-yellow-700 space-y-2">
              <p><strong>For Email:</strong> Update your .env file with EMAIL_USERNAME, EMAIL_PASSWORD, and ADMIN_EMAIL</p>
              <p><strong>For WhatsApp:</strong> Set up WhatsApp Business API and add WHATSAPP_TOKEN, WHATSAPP_PHONE_ID, and ADMIN_WHATSAPP_NUMBER</p>
              <p><strong>Documentation:</strong> Check NOTIFICATION_SETUP.md for detailed instructions</p>
            </div>
          </div>

          {/* Back Button */}
          <div className="mt-8">
            <a
              href="/admin"
              className="inline-flex items-center gap-2 text-blue-600 hover:text-blue-800 font-medium"
            >
              ← Back to Admin Dashboard
            </a>
          </div>
        </div>
      </div>
    </main>
  );
}
