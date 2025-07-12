'use client';

import { useEffect, useState } from 'react';
import { useImageCache } from '@/hooks/useImageCache';

type Creator = {
  _id: string;
  username: string;
  price_2_story: number;
  price_reel_story: number;
  profile_pic_url: string;
  profile_url: string;
  follower_count: number;
  following_count: number;
  avg_reel_views: number;
  avg_story_views: number;
};

type CartItem = {
  creator_id: string;
  option: '2story' | 'reel+story';
};

export default function CreatorsPage() {
  const [creators, setCreators] = useState<Creator[]>([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);

  const [cart, setCart] = useState<Map<string, CartItem>>(new Map());

  const [minFollowers, setMinFollowers] = useState(0);
  const [maxFollowers, setMaxFollowers] = useState(Number.MAX_SAFE_INTEGER);
  const [minReelViews, setMinReelViews] = useState(0);
  const [minStoryViews, setMinStoryViews] = useState(0);
  const [sortField, setSortField] = useState<'follower_count' | 'avg_reel_views' | 'avg_story_views'>('follower_count');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  // download & cache all creator images
  const imageMap = useImageCache(creators);

  useEffect(() => {
    const fetchCreators = async () => {
      try {
        const res = await fetch(`${base}/creators/all`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data: Creator[] = await res.json();
        setCreators(data);
      } catch (err: any) {
        setFetchError(err.message || 'Unknown error');
      } finally {
        setLoading(false);
      }
    };
    fetchCreators();
  }, [base]);

  const updateCart = (creator_id: string, option: '2story' | 'reel+story') => {
    setCart(prev => {
      const updated = new Map(prev);
      const current = updated.get(creator_id);
      if (current?.option === option) {
        updated.delete(creator_id);
      } else {
        updated.set(creator_id, { creator_id, option });
      }
      return updated;
    });
  };

  const saveCart = async () => {
    const token = localStorage.getItem('token');
    if (!token) return alert('Please log in first.');

    const items = Array.from(cart.values());

    const res = await fetch(`${base}/cart/add`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ items }),
    });

    if (!res.ok) {
      const errText = await res.text();
      console.error('Failed to save cart:', errText);
      return alert(`Error saving cart: ${errText}`);
    }

    alert('Cart saved successfully!');
  };

  const filtered = creators.filter(c =>
    c.follower_count >= minFollowers &&
    c.follower_count <= maxFollowers &&
    c.avg_reel_views >= minReelViews &&
    c.avg_story_views >= minStoryViews
  );

  const sorted = [...filtered].sort((a, b) => {
    const diff = a[sortField] - b[sortField];
    return sortOrder === 'asc' ? diff : -diff;
  });

  if (loading) return <p className="p-8">Loading creators…</p>;
  if (fetchError) return <p className="p-8 text-red-600">Error: {fetchError}</p>;
  if (!creators.length) return <p className="p-8">No creators found.</p>;

  return (
    <main className="p-8">
      <h1 className="text-2xl font-bold mb-4">Creators</h1>

      {/* Filters */}
      <div className="flex flex-wrap gap-4 mb-6">
        {/* ... same filter inputs as before ... */}
        {/* omitted here for brevity */}
      </div>

      {/* Save Button */}
      <button
        onClick={saveCart}
        disabled={!cart.size}
        className={`mb-4 px-4 py-2 rounded text-white ${
          cart.size ? 'bg-blue-600 hover:bg-blue-700' : 'bg-gray-400 cursor-not-allowed'
        }`}
      >
        Save Cart ({cart.size})
      </button>

      {/* List */}
      <ul className="divide-y">
        {sorted.map((c) => {
          const selected = cart.get(c._id)?.option;
          return (
            <li key={c._id} className="py-4 flex items-center space-x-4">
              {/* <-- now pointing at your proxy URL --> */}
              <img
                src={imageMap[c._id] ?? 'https://via.placeholder.com/48'}
                alt={c.username}
                className="w-12 h-12 rounded-full"
                onError={(e) => {
                  (e.target as HTMLImageElement).src = 'https://via.placeholder.com/48';
                }}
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
                  Followers: {c.follower_count.toLocaleString()} •
                  Following: {c.following_count.toLocaleString()} •
                  Reel Avg: {c.avg_reel_views.toLocaleString()} •
                  Story Avg: {c.avg_story_views.toLocaleString()}
                </div>
              </div>
              <div className="flex flex-col gap-1 ml-auto">
                <button
                  onClick={() => updateCart(c._id, '2story')}
                  className={`px-3 py-1 rounded text-white ${
                    selected === '2story'
                      ? 'bg-red-500 hover:bg-red-600'
                      : 'bg-green-500 hover:bg-green-600'
                  }`}
                >
                  ₹{c.price_2_story || 0} – 2 Story
                </button>
                <button
                  onClick={() => updateCart(c._id, 'reel+story')}
                  className={`px-3 py-1 rounded text-white ${
                    selected === 'reel+story'
                      ? 'bg-red-500 hover:bg-red-600'
                      : 'bg-green-500 hover:bg-green-600'
                  }`}
                >
                  ₹{c.price_reel_story || 0} – Reel + Story
                </button>
              </div>
            </li>
          );
        })}
      </ul>
    </main>
  );
}
