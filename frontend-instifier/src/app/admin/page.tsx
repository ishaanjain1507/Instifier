'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import OnboardingBanner from './components/OnboardingBanner';
import { AdminDashboardStats } from '../../components/admin/AdminDashboardStats';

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
      <div className="container mx-auto px-4 max-w-6xl">
        {/* Onboarding Banner */}
        <OnboardingBanner />
        
        {/* Dashboard Stats */}
        <AdminDashboardStats baseUrl={base} />
        
        {/* Main Dashboard */}
        <div className="bg-white/80 rounded-2xl shadow-xl px-10 py-12 flex flex-col items-center">
          <h1 className="text-3xl md:text-4xl font-extrabold mb-6 text-blue-900 tracking-tight drop-shadow-sm">Admin Dashboard</h1>
          <div className="w-full grid grid-cols-1 md:grid-cols-2 gap-6 mt-6 max-w-4xl">
            <Link href="/admin/users" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-indigo-50 hover:bg-indigo-100 text-indigo-700 font-semibold text-lg shadow transition-all">
              <svg className="w-6 h-6 text-indigo-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m3 4.197a4 4 0 11-8 0 4 4 0 018 0z"/></svg>
              Manage Users
            </Link>
            <Link href="/admin/creators" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-blue-50 hover:bg-blue-100 text-blue-700 font-semibold text-lg shadow transition-all">
              <svg className="w-6 h-6 text-blue-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M17 20h5v-2a4 4 0 0 0-3-3.87M9 20H4v-2a4 4 0 0 1 3-3.87m9-4.13a4 4 0 1 0-8 0 4 4 0 0 0 8 0z"/></svg>
              Manage Creators
            </Link>
            <Link href="/admin/orders" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-cyan-50 hover:bg-cyan-100 text-cyan-700 font-semibold text-lg shadow transition-all">
              <svg className="w-6 h-6 text-cyan-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z"/></svg>
              Order Management
            </Link>
            <Link href="/admin/notifications" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-green-50 hover:bg-green-100 text-green-700 font-semibold text-lg shadow transition-all">
              <svg className="w-6 h-6 text-green-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M15 17h5l-5 5-5-5h5V3h0v14z"/></svg>
              Notifications
            </Link>
            <Link href="/admin/settings" className="flex items-center gap-3 px-6 py-4 rounded-xl bg-purple-50 hover:bg-purple-100 text-purple-700 font-semibold text-lg shadow transition-all">
              <svg className="w-6 h-6 text-purple-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"/><path d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/></svg>
              Settings
            </Link>
            <div className="md:col-span-2">
              <Link href="/admin/orders" className="flex items-center justify-center gap-3 px-6 py-4 rounded-xl bg-gradient-to-r from-orange-50 to-red-50 hover:from-orange-100 hover:to-red-100 text-orange-700 font-semibold text-lg shadow transition-all w-full">
                <svg className="w-6 h-6 text-orange-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/></svg>
                View Analytics & Reports
              </Link>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
