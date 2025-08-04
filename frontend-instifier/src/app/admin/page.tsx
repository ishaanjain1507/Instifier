'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import OnboardingBanner from './components/OnboardingBanner';

export default function AdminDashboard() {
  const [isAdmin, setIsAdmin] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  useEffect(() => {
    const checkAdmin = async () => {
      const token = localStorage.getItem('token');
      if (!token) {
        setError('Not logged in');
        setLoading(false);
        return;
      }
      try {
        const res = await fetch(`${base}/auth/me`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await res.json();
        if (data.is_admin) {
          setIsAdmin(true);
        } else {
          setError('Access denied: Not an admin');
        }
      } catch (err) {
        console.error(err);
        setError('Failed to verify admin status');
      } finally {
        setLoading(false);
      }
    };
    checkAdmin();
  }, [base]);

  if (loading) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-md w-full text-center">
        <span className="text-blue-700 animate-pulse text-lg font-semibold">Checking admin access…</span>
      </div>
    </main>
  );
  if (error) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-md w-full text-center">
        <span className="text-red-600 text-lg font-semibold">{error}</span>
      </div>
    </main>
  );

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-cyan-100 py-8">
      <div className="container mx-auto px-4 max-w-4xl">
        {/* Onboarding Banner */}
        <OnboardingBanner />
        
        {/* Main Dashboard */}
        <div className="bg-white/80 rounded-2xl shadow-xl px-10 py-12 flex flex-col items-center">
          <h1 className="text-3xl md:text-4xl font-extrabold mb-6 text-blue-900 tracking-tight drop-shadow-sm">Admin Dashboard</h1>
          <ul className="w-full flex flex-col gap-6 mt-6 max-w-lg">
            <li>
              <Link href="/admin/creators" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-blue-50 hover:bg-blue-100 text-blue-700 font-semibold text-lg shadow transition-all">
                <svg className="w-6 h-6 text-blue-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M17 20h5v-2a4 4 0 0 0-3-3.87M9 20H4v-2a4 4 0 0 1 3-3.87m9-4.13a4 4 0 1 0-8 0 4 4 0 0 0 8 0z"/></svg>
                Manage Creators
              </Link>
            </li>
            <li>
              <Link href="/admin/orders" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-cyan-50 hover:bg-cyan-100 text-cyan-700 font-semibold text-lg shadow transition-all">
                <svg className="w-6 h-6 text-cyan-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M3 7h18M3 12h18M3 17h18"/></svg>
                View All Orders
              </Link>
            </li>
            <li>
              <Link href="/admin/notifications" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-green-50 hover:bg-green-100 text-green-700 font-semibold text-lg shadow transition-all">
                <svg className="w-6 h-6 text-green-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M15 17h5l-5 5-5-5h5V3h0v14z"/></svg>
                Notification Settings
              </Link>
            </li>
            <li>
              <Link href="/admin/settings" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-purple-50 hover:bg-purple-100 text-purple-700 font-semibold text-lg shadow transition-all">
                <svg className="w-6 h-6 text-purple-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"/><path d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/></svg>
                Setup Notifications
              </Link>
            </li>
          </ul>
        </div>
      </div>
    </main>
  );
}
