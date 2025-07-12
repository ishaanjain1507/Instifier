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

  if (loading) return <p className="p-8">Loading…</p>;
  if (error)   return <p className="p-8 text-red-600">{error}</p>;

  return (
    <main className="p-8">
      <h1 className="text-2xl font-bold mb-6">My Cart</h1>

      {items.length === 0 ? (
        <p>
          Your cart is empty.{' '}
          <Link href="/creators" className="text-blue-600 underline">
            Browse creators
          </Link>
        </p>
      ) : (
        <>
          <ul className="divide-y">
            {items.map((item) => {
              const c = creators.find((c) => c._id === item.creator_id);
              if (!c) return null;
              const price = item.option === '2story'
                ? (c.price_2_story ?? 0)
                : (c.price_reel_story ?? 0);

              return (
                <li key={c._id} className="py-4 flex items-center space-x-4">
                  <img
                    src={imageMap[c._id] ?? 'https://via.placeholder.com/48'}
                    alt={c.username}
                    className="w-12 h-12 rounded-full"
                    onError={(e) =>
                      ((e.target as HTMLImageElement).src = 'https://via.placeholder.com/48')
                    }
                  />
                  <div className="flex-1">
                    <a
                      href={c.profile_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="font-semibold text-lg"
                    >
                      {c.username}
                    </a>
                    <div className="text-sm text-gray-600">
                      Option: <strong>{item.option}</strong> • ₹{price}
                    </div>
                  </div>
                  <button
                    onClick={() => remove(c._id)}
                    className="bg-red-500 text-white px-3 py-1 rounded"
                  >
                    Remove
                  </button>
                </li>
              );
            })}
          </ul>
          <div className="mt-6 text-lg font-medium">
            Total: ₹{total.toLocaleString()}
          </div>
        </>
      )}
    </main>
  );
}
