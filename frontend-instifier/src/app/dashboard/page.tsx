'use client';

import { useEffect, useState } from 'react';

export default function DashboardPage() {
  const [email, setEmail] = useState<string>('');        // will hold real email
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  const base = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000';

  useEffect(() => {
    const fetchMe = async () => {
      const token = localStorage.getItem('token');
      if (!token) {
        setErr('Not logged in');
        setLoading(false);
        return;
      }
      try {
        const res = await fetch(`${base}/auth/me`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json() as { email: string };
        setEmail(data.email);
      } catch (e: any) {
        console.error('Failed to fetch /auth/me:', e);
        setErr('Unable to load user');
      } finally {
        setLoading(false);
      }
    };
    fetchMe();
  }, []);

  if (loading) return <p className="p-8">Loading dashboard…</p>;
  if (err)     return <p className="p-8 text-red-600">Error: {err}</p>;

  return (
    <main className="p-8">
      <h1 className="text-2xl font-bold mb-4">Dashboard</h1>
      <p className="mb-6">Welcome, <span className="font-medium">{email}</span>!</p>

      <div className="space-x-4">
        <a href="/creators" className="px-4 py-2 bg-blue-600 text-white rounded">
          View All Creators
        </a>
        <a href="/cart" className="px-4 py-2 bg-green-600 text-white rounded">
          My Cart
        </a>
      </div>
    </main>
  );
}
