'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';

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

  if (loading) return <p className="p-4">Checking admin access…</p>;
  if (error) return <p className="p-4 text-red-600">{error}</p>;

  return (
    <main className="p-6 space-y-4">
      <h1 className="text-2xl font-bold">Admin Dashboard</h1>
      <ul className="list-disc list-inside space-y-2">
        <li>
          <Link href="/admin/creators" className="text-blue-600 underline">
            Manage Creators
          </Link>
        </li>
        <li>
          <Link href="/admin/orders" className="text-blue-600 underline">
            View All Orders
          </Link>
        </li>
      </ul>
    </main>
  );
}
