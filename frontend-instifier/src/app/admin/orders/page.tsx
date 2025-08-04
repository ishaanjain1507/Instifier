'use client';

import { useEffect, useState } from 'react';

interface Order {
  _id: string;
  user_id: string;
  total_price: number;
  items: {
    creator_id: string;
    option: string;
  }[];
  created_at?: string;
}

export default function AdminOrdersPage() {
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  useEffect(() => {
    const fetchOrders = async () => {
      const token = localStorage.getItem('token');
      try {
        const res = await fetch(`${base}/admin/orders`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });
        const json = await res.json();
        if (Array.isArray(json)) {
          setOrders(json);
        } else {
          setError(json.detail || 'Invalid response');
        }
      } catch (err) {
        setError('Error fetching orders');
      } finally {
        setLoading(false);
      }
    };

    fetchOrders();
  }, [base]);

  if (loading) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-md w-full text-center">
        <span className="text-blue-700 animate-pulse text-lg font-semibold">Loading…</span>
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
    <main className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100 p-4">
      <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-4xl w-full">
        <h1 className="text-3xl md:text-4xl font-extrabold mb-8 text-blue-900 tracking-tight drop-shadow-sm text-center">Admin: View Orders</h1>
        {orders.length === 0 ? (
          <p className="text-center text-lg text-gray-700">No orders found.</p>
        ) : (
          <ul className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {orders.map((o) => (
              <li key={o._id} className="bg-gray-50 rounded-xl shadow p-6 flex flex-col gap-2">
                <div className="flex justify-between items-center mb-2">
                  <span className="font-medium text-blue-800">User: {o.user_id}</span>
                  <span className="text-green-700 font-bold">₹{o.total_price}</span>
                </div>
                <div className="text-sm text-gray-500 mb-2">
                  {o.created_at && new Date(o.created_at).toLocaleString()}
                </div>
                <ul className="ml-2 list-disc text-sm">
                  {o.items.map((item, i) => (
                    <li key={i} className="mb-1">
                      Creator: <a
                        href={`https://instagram.com/${item.username || item.creator_id}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-bold text-blue-700 hover:underline"
                      >{item.username || item.creator_id}</a> <span className="text-gray-600">({item.option})</span>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        )}
      </div>
    </main>
  );
}