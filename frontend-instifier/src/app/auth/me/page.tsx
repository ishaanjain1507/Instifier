'use client';

import { useEffect, useState } from 'react';

export default function MePage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  useEffect(() => {
    const fetchMe = async () => {
      const token = localStorage.getItem('token');
      if (!token) {
        setError('No token found. Please login first.');
        setLoading(false);
        return;
      }

      try {
        const res = await fetch(`${base}/auth/me`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });
        const json = await res.json();
        if (res.ok) {
          setData(json);
        } else {
          setError(json.detail || 'Failed to fetch user info');
        }
      } catch (err) {
        console.error(err);
        setError('Network or server error');
      } finally {
        setLoading(false);
      }
    };

    fetchMe();
  }, [base]);

  const handlePromote = async () => {
    const email = data?.email;
    if (!email) return;

    try {
      const res = await fetch(`${base}/auth/promote?email=${email}`, {
        method: 'POST',
      });
      const json = await res.json();
      if (res.ok) {
        setMessage(`✅ Success: ${json.email} is now admin.`);
      } else {
        setMessage(`❌ Error: ${json.detail || 'Unknown error'}`);
      }
    } catch (err) {
      setMessage('❌ Network error while promoting.');
    }
  };

  if (loading) return <p className="p-4">Loading...</p>;
  if (error) return <p className="p-4 text-red-600">{error}</p>;

  return (
    <main className="p-6">
      <h1 className="text-2xl font-bold mb-4">Your Profile Info</h1>

      <pre className="bg-gray-100 p-4 rounded border text-sm mb-4">
        {JSON.stringify(data, null, 2)}
      </pre>

      {!data?.is_admin && (
        <button
          onClick={handlePromote}
          className="bg-blue-600 text-white px-4 py-2 rounded"
        >
          Promote me to admin
        </button>
      )}

      {message && <p className="mt-4 text-sm text-blue-700">{message}</p>}
    </main>
  );
}
