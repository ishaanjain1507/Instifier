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

  if (loading) return <p className="p-4">Loading...</p>;
  if (error) return <p className="p-4 text-red-600">{error}</p>;

  return (
    <main className="p-6">
      <h1 className="text-2xl font-bold mb-6">Admin: View Orders</h1>

      {orders.length === 0 ? (
        <p>No orders found.</p>
      ) : (
        <ul className="space-y-4">
          {orders.map((o) => (
            <li key={o._id} className="border p-4 rounded">
              <p className="font-medium">User: {o.user_id}</p>
              <p>Total: ₹{o.total_price}</p>
              <p className="text-sm text-gray-500">
                {o.created_at && new Date(o.created_at).toLocaleString()}
              </p>
              <ul className="mt-2 ml-4 list-disc text-sm">
                {o.items.map((item, i) => (
                  <li key={i}>
                    Creator: {item.creator_id} ({item.option})
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}