'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useImageCache } from '@/hooks/useImageCache';

type CartItem = {
  creator_id: string;
  option: '2story' | 'reel+story';
};

type Creator = {
  _id: string;
  username: string;
  profile_pic_url: string;
  profile_url: string;
  follower_count: number;
  avg_reel_views: number;
  avg_story_views: number;
  price_2_story?: number;
  price_reel_story?: number;
};

export default function CartPage() {
  const [items, setItems] = useState<CartItem[]>([]);
  const [creators, setCreators] = useState<Creator[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  // fetch cart + creator details
  useEffect(() => {
    const fetchCart = async () => {
      const token = localStorage.getItem('token');
      if (!token) {
        setError('Please login to view cart');
        setLoading(false);
        return;
      }

      try {
        const res = await fetch(`${base}/cart/view`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await res.json();
        const cartItems: CartItem[] = data.items || [];
        setItems(cartItems);

        const creatorList: Creator[] = await Promise.all(
          cartItems.map((item) =>
            fetch(`${base}/creators/profile/id/${item.creator_id}`).then((r) => r.json())
          )
        );
        setCreators(creatorList);
      } catch (err: any) {
        console.error(err);
        setError('Failed to load cart');
      } finally {
        setLoading(false);
      }
    };

    fetchCart();
  }, [base]);

  // wire up image‑proxy URLs
  const imageMap = useImageCache(creators);

  // compute total
  const total = items.reduce((sum, item) => {
    const c = creators.find((c) => c._id === item.creator_id);
    if (!c) return sum;
    const price = item.option === '2story' ? (c.price_2_story ?? 0) : (c.price_reel_story ?? 0);
    return sum + price;
  }, 0);

  // remove an item
  const remove = async (creator_id: string) => {
    const updated = items.filter((i) => i.creator_id !== creator_id);
    setItems(updated);

    const token = localStorage.getItem('token');
    if (!token) return;

    await fetch(`${base}/cart/add`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ items: updated }),
    });
  };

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
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-2xl w-full">
        <h1 className="text-3xl md:text-4xl font-extrabold mb-6 text-blue-900 tracking-tight drop-shadow-sm text-center">My Cart</h1>
        {items.length === 0 ? (
          <div className="text-center text-lg text-gray-700">
            <p>Your cart is empty.</p>
            <Link href="/creators" className="inline-block mt-4 px-6 py-2 rounded-lg bg-gradient-to-r from-blue-600 to-cyan-500 text-white font-semibold shadow hover:from-blue-700 hover:to-cyan-600 transition-all">Browse creators</Link>
          </div>
        ) : (
          <>
            <ul className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-6">
              {items.map((item) => {
                const c = creators.find((c) => c._id === item.creator_id);
                if (!c) return null;
                const price = item.option === '2story'
                  ? (c.price_2_story ?? 0)
                  : (c.price_reel_story ?? 0);

                return (
                  <li key={c._id} className="bg-gray-50 rounded-xl shadow p-5 flex items-center gap-4">
                    <img
                      src={imageMap[c._id] ?? 'https://via.placeholder.com/64'}
                      alt={c.username}
                      className="w-16 h-16 rounded-full border-2 border-blue-200 shadow"
                      onError={(e) =>
                        ((e.target as HTMLImageElement).src = 'https://via.placeholder.com/64')
                      }
                    />
                    <div className="flex-1">
                      <a
                        href={`https://instagram.com/${c.username}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-bold text-lg text-blue-700 hover:underline"
                      >
                        {c.username}
                      </a>
                      <div className="text-sm text-gray-600 mt-1">
                        Option: <span className="font-semibold text-blue-800">{item.option}</span> • <span className="font-semibold text-green-700">₹{price}</span>
                      </div>
                    </div>
                    <button
                      onClick={() => remove(c._id)}
                      className="transition-all duration-150 px-4 py-2 rounded-lg font-semibold text-white shadow bg-gradient-to-r from-red-500 to-pink-500 hover:from-red-600 hover:to-pink-600 focus:outline-none focus:ring-2 focus:ring-red-400 focus:ring-offset-2"
                    >
                      Remove
                    </button>
                  </li>
                );
              })}
            </ul>
            <div className="mt-10 text-xl font-bold text-right text-blue-900">
              Total: <span className="text-green-700">₹{total.toLocaleString()}</span>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
