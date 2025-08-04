'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

interface NotificationStatus {
  email_notifications: {
    configured: boolean;
  };
  whatsapp_notifications: {
    configured: boolean;
  };
}

export default function OnboardingBanner() {
  const [status, setStatus] = useState<NotificationStatus | null>(null);
  const [dismissed, setDismissed] = useState(false);

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  useEffect(() => {
    const fetchStatus = async () => {
      const token = localStorage.getItem('token');
      const isDismissed = localStorage.getItem('notification-onboarding-dismissed');
      
      if (isDismissed) {
        setDismissed(true);
        return;
      }

      try {
        const res = await fetch(`${base}/admin/notification-status`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) {
          const data = await res.json();
          setStatus(data);
        }
      } catch (err) {
        console.error('Failed to fetch notification status:', err);
      }
    };

    fetchStatus();
  }, [base]);

  const dismissBanner = () => {
    setDismissed(true);
    localStorage.setItem('notification-onboarding-dismissed', 'true');
  };

  if (dismissed || !status || status.email_notifications.configured) {
    return null;
  }

  return (
    <div className="bg-gradient-to-r from-blue-500 to-purple-600 text-white p-6 rounded-lg mb-8 shadow-lg">
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-3 mb-3">
            <span className="text-2xl">🔔</span>
            <h3 className="text-xl font-bold">Setup Notifications to Stay Informed!</h3>
          </div>
          <p className="mb-4 text-blue-100">
            Get instant alerts when new users register or orders are placed. Set up email notifications in just 2 minutes!
          </p>
          <div className="flex flex-wrap gap-3">
            <Link
              href="/admin/settings"
              className="bg-white text-blue-600 px-6 py-2 rounded-lg font-medium hover:bg-blue-50 transition-colors"
            >
              🚀 Setup Now (2 minutes)
            </Link>
            <button
              onClick={dismissBanner}
              className="bg-blue-400 bg-opacity-50 text-white px-4 py-2 rounded-lg hover:bg-opacity-70 transition-colors"
            >
              Maybe Later
            </button>
          </div>
        </div>
        <button
          onClick={dismissBanner}
          className="text-blue-200 hover:text-white text-xl ml-4"
        >
          ×
        </button>
      </div>
      
      <div className="mt-4 pt-4 border-t border-blue-400 border-opacity-30">
        <h4 className="font-semibold mb-2">✨ What you'll get:</h4>
        <div className="grid md:grid-cols-2 gap-2 text-sm text-blue-100">
          <div>📧 Email alerts for new users</div>
          <div>💰 Order notifications with details</div>
          <div>📱 Optional WhatsApp integration</div>
          <div>⚡ Real-time business insights</div>
        </div>
      </div>
    </div>
  );
}
