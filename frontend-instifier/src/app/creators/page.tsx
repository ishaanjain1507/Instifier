'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { 
  Search, 
  Filter, 
  Users, 
  Eye, 
  Heart, 
  Star, 
  ExternalLink,
  Grid,
  List,
  TrendingUp,
  Shield,
  Plus,
  Check
} from 'lucide-react';

type Creator = {
  _id: string;
  username: string;
  full_name?: string;
  bio?: string;
  profile_pic_url: string;
  profile_url: string;
  follower_count: number;
  following_count: number;
  posts_count?: number;
  avg_reel_views: number;
  avg_story_views: number;
  is_verified?: boolean;
  category?: string;
  engagement_rate?: number;
  hashtags?: string[];
};

type CartItem = {
  creator_id: string;
  option: 'collaborate' | 'hire' | 'shortlist';
};

export default function CreatorsPage() {
  const [creators, setCreators] = useState<Creator[]>([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [cart, setCart] = useState<Map<string, CartItem>>(new Map());
  
  // UI State
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [searchTerm, setSearchTerm] = useState('');
  const [showFilters, setShowFilters] = useState(false);
  
  // Filters
  const [minFollowers, setMinFollowers] = useState(0);
  const [maxFollowers, setMaxFollowers] = useState(Number.MAX_SAFE_INTEGER);
  const [minReelViews, setMinReelViews] = useState(0);
  const [selectedCategory, setSelectedCategory] = useState('');
  const [verifiedOnly, setVerifiedOnly] = useState(false);
  const [sortField, setSortField] = useState<'follower_count' | 'avg_reel_views' | 'engagement_rate'>('follower_count');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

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

  const updateCart = (creator_id: string, option: 'collaborate' | 'hire' | 'shortlist') => {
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
    if (!token) {
      window.location.href = '/auth/login';
      return;
    }

    const items = Array.from(cart.values());

    try {
      const res = await fetch(`${base}/cart/bulk-add`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ items }),
      });

      if (!res.ok) {
        const errorData = await res.json();
        throw new Error(errorData.detail || 'Failed to save cart');
      }

      const result = await res.json();
      
      // Show success message
      alert(`${result.total_items} creators saved to cart successfully!`);
      setCart(new Map()); // Clear selections
    } catch (error: any) {
      console.error('Failed to save cart:', error);
      alert(`Error saving cart: ${error.message}`);
    }
  };

  // Filter and sort creators
  const filtered = creators.filter(c => {
    const matchesSearch = !searchTerm || 
      c.username?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.full_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.bio?.toLowerCase().includes(searchTerm.toLowerCase());
    
    const matchesFollowers = (c.follower_count || 0) >= minFollowers && (c.follower_count || 0) <= maxFollowers;
    const matchesViews = (c.avg_reel_views || 0) >= minReelViews;
    const matchesCategory = !selectedCategory || c.category === selectedCategory;
    const matchesVerified = !verifiedOnly || c.is_verified;

    return matchesSearch && matchesFollowers && matchesViews && matchesCategory && matchesVerified;
  });

  const sorted = [...filtered].sort((a, b) => {
    const diff = (a[sortField] || 0) - (b[sortField] || 0);
    return sortOrder === 'asc' ? diff : -diff;
  });

  const categories = [...new Set(creators.map(c => c.category).filter(Boolean))];

  const formatNumber = (num: number) => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num.toLocaleString();
  };

  const getEngagementColor = (rate?: number) => {
    if (!rate) return 'text-gray-500';
    if (rate >= 5) return 'text-green-600';
    if (rate >= 3) return 'text-yellow-600';
    return 'text-red-600';
  };

  if (loading) return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-indigo-50 via-blue-50 to-cyan-100">
      <div className="bg-white/90 backdrop-blur-sm rounded-3xl shadow-2xl px-8 py-10 max-w-md w-full text-center border border-white/20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
        <span className="text-blue-700 text-lg font-semibold">Discovering amazing creators…</span>
      </div>
    </div>
  );

  if (fetchError) return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-red-50 to-pink-100">
      <div className="bg-white/90 backdrop-blur-sm rounded-3xl shadow-2xl px-8 py-10 max-w-md w-full text-center border border-white/20">
        <div className="text-red-500 text-6xl mb-4">⚠️</div>
        <span className="text-red-600 text-lg font-semibold">Error: {fetchError}</span>
        <button 
          onClick={() => window.location.reload()} 
          className="mt-4 px-6 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors"
        >
          Retry
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-blue-50 to-cyan-100">
      {/* Header */}
      <div className="bg-white/80 backdrop-blur-sm border-b border-white/20 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <Link href="/dashboard" className="text-2xl font-bold text-gray-800">
              Instifier
            </Link>
            
            <div className="flex items-center space-x-4">
              {cart.size > 0 && (
                <button
                  onClick={saveCart}
                  className="flex items-center space-x-2 px-4 py-2 bg-gradient-to-r from-green-500 to-emerald-500 text-white font-semibold rounded-lg hover:from-green-600 hover:to-emerald-600 transition-all duration-200 shadow-lg"
                >
                  <Plus size={18} />
                  <span>Save to Cart ({cart.size})</span>
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Page Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            Discover Amazing Creators ✨
          </h1>
          <p className="text-gray-600 text-lg">
            Find the perfect content creators for your brand collaborations
          </p>
        </div>

        {/* Search and Controls */}
        <div className="mb-8 space-y-4">
          {/* Search Bar */}
          <div className="relative">
            <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
            <input
              type="text"
              placeholder="Search creators by username, name, or bio..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-12 pr-4 py-3 bg-white/80 backdrop-blur-sm border border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-lg"
            />
          </div>

          {/* Controls */}
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center space-x-4">
              <button
                onClick={() => setShowFilters(!showFilters)}
                className={`flex items-center space-x-2 px-4 py-2 rounded-lg font-medium transition-colors ${
                  showFilters 
                    ? 'bg-blue-100 text-blue-700' 
                    : 'bg-white/80 text-gray-700 hover:bg-gray-100'
                }`}
              >
                <Filter size={18} />
                <span>Filters</span>
              </button>

              <div className="flex items-center space-x-2 bg-white/80 rounded-lg p-1">
                <button
                  onClick={() => setViewMode('grid')}
                  className={`p-2 rounded-md transition-colors ${
                    viewMode === 'grid' ? 'bg-blue-500 text-white' : 'text-gray-600 hover:text-gray-800'
                  }`}
                >
                  <Grid size={18} />
                </button>
                <button
                  onClick={() => setViewMode('list')}
                  className={`p-2 rounded-md transition-colors ${
                    viewMode === 'list' ? 'bg-blue-500 text-white' : 'text-gray-600 hover:text-gray-800'
                  }`}
                >
                  <List size={18} />
                </button>
              </div>
            </div>

            <div className="flex items-center space-x-4">
              <span className="text-gray-600">
                {sorted.length} creator{sorted.length !== 1 ? 's' : ''} found
              </span>
            </div>
          </div>
        </div>

        {/* Filters Panel */}
        {showFilters && (
          <div className="mb-8 bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-white/20 shadow-lg">
            <h3 className="text-lg font-semibold text-gray-800 mb-4">Filter Creators</h3>
            
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              {/* Followers Range */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Minimum Followers
                </label>
                <input
                  type="number"
                  value={minFollowers}
                  onChange={(e) => setMinFollowers(Number(e.target.value))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="0"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Maximum Followers
                </label>
                <input
                  type="number"
                  value={maxFollowers === Number.MAX_SAFE_INTEGER ? '' : maxFollowers}
                  onChange={(e) => setMaxFollowers(e.target.value ? Number(e.target.value) : Number.MAX_SAFE_INTEGER)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="No limit"
                />
              </div>

              {/* Category */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Category
                </label>
                <select
                  value={selectedCategory}
                  onChange={(e) => setSelectedCategory(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">All Categories</option>
                  {categories.map(category => (
                    <option key={category} value={category}>
                      {category ? category.charAt(0).toUpperCase() + category.slice(1) : 'Unknown'}
                    </option>
                  ))}
                </select>
              </div>

              {/* Sort */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Sort By
                </label>
                <select
                  value={`${sortField}-${sortOrder}`}
                  onChange={(e) => {
                    const [field, order] = e.target.value.split('-');
                    setSortField(field as any);
                    setSortOrder(order as any);
                  }}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="follower_count-desc">Most Followers</option>
                  <option value="follower_count-asc">Least Followers</option>
                  <option value="avg_reel_views-desc">Most Reel Views</option>
                  <option value="avg_reel_views-asc">Least Reel Views</option>
                  <option value="engagement_rate-desc">Best Engagement</option>
                  <option value="engagement_rate-asc">Lowest Engagement</option>
                </select>
              </div>
            </div>

            <div className="mt-4 flex items-center">
              <input
                type="checkbox"
                id="verifiedOnly"
                checked={verifiedOnly}
                onChange={(e) => setVerifiedOnly(e.target.checked)}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <label htmlFor="verifiedOnly" className="ml-2 text-sm text-gray-700">
                Show only verified creators
              </label>
            </div>
          </div>
        )}

        {/* Creators Grid/List */}
        <div className={viewMode === 'grid' 
          ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6' 
          : 'space-y-4'
        }>
          {sorted.map((creator) => {
            const selected = cart.get(creator._id);
            
            return (
              <div
                key={creator._id}
                className={`bg-white/80 backdrop-blur-sm rounded-2xl border border-white/20 shadow-lg hover:shadow-xl transition-all duration-300 ${
                  viewMode === 'grid' ? 'p-6' : 'p-4 flex items-center space-x-4'
                }`}
              >
                {/* Creator Info */}
                <div className={viewMode === 'grid' ? 'mb-4' : 'flex-shrink-0'}>
                  <div className="flex items-center space-x-3 mb-3">
                    <div className="relative">
                      <img
                        src={creator.profile_pic_url || '/placeholder-avatar.png'}
                        alt={creator.username}
                        className="w-12 h-12 rounded-full border-2 border-blue-200 shadow"
                        onError={(e) => {
                          (e.target as HTMLImageElement).src = 'https://via.placeholder.com/64?text=' + encodeURIComponent(creator.username.charAt(0).toUpperCase());
                        }}
                      />
                      {creator.is_verified && (
                        <Shield className="absolute -top-1 -right-1 w-4 h-4 text-blue-500 bg-white rounded-full" />
                      )}
                    </div>
                    
                    <div className="flex-1">
                      <div className="flex items-center space-x-2">
                        <h3 className="font-bold text-gray-800">@{creator.username}</h3>
                        {creator.is_verified && (
                          <Star className="w-4 h-4 text-blue-500" />
                        )}
                      </div>
                      {creator.full_name && (
                        <p className="text-sm text-gray-600">{creator.full_name}</p>
                      )}
                      {creator.category && (
                        <span className="inline-block mt-1 px-2 py-1 text-xs font-medium bg-blue-100 text-blue-800 rounded-full">
                          {creator.category}
                        </span>
                      )}
                    </div>

                    {creator.profile_url ? (
                      <Link
                        href={creator.profile_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-2 text-gray-400 hover:text-blue-500 transition-colors"
                      >
                        <ExternalLink size={16} />
                      </Link>
                    ) : (
                      <a
                        href={`https://instagram.com/${creator.username}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-2 text-gray-400 hover:text-blue-500 transition-colors"
                      >
                        <ExternalLink size={16} />
                      </a>
                    )}
                  </div>

                  {creator.bio && viewMode === 'grid' && (
                    <p className="text-sm text-gray-600 mb-3 line-clamp-2">
                      {creator.bio}
                    </p>
                  )}
                </div>

                {/* Stats */}
                <div className={`${viewMode === 'grid' ? 'mb-4' : 'flex-1'}`}>
                  <div className={`${viewMode === 'grid' ? 'grid grid-cols-2 gap-3' : 'flex space-x-6'}`}>
                    <div className="flex items-center space-x-2">
                      <Users className="w-4 h-4 text-blue-500" />
                      <div>
                        <p className="text-xs text-gray-500">Followers</p>
                        <p className="font-semibold text-gray-800">{formatNumber(creator.follower_count || 0)}</p>
                      </div>
                    </div>

                    <div className="flex items-center space-x-2">
                      <Eye className="w-4 h-4 text-green-500" />
                      <div>
                        <p className="text-xs text-gray-500">Avg Views</p>
                        <p className="font-semibold text-gray-800">{formatNumber(creator.avg_reel_views || 0)}</p>
                      </div>
                    </div>

                    {creator.engagement_rate && (
                      <div className="flex items-center space-x-2">
                        <TrendingUp className={`w-4 h-4 ${getEngagementColor(creator.engagement_rate)}`} />
                        <div>
                          <p className="text-xs text-gray-500">Engagement</p>
                          <p className={`font-semibold ${getEngagementColor(creator.engagement_rate)}`}>
                            {creator.engagement_rate.toFixed(1)}%
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {/* Action Buttons */}
                <div className={`${viewMode === 'grid' ? 'flex space-x-2' : 'flex-shrink-0 flex space-x-2'}`}>
                  <button
                    onClick={() => updateCart(creator._id, 'shortlist')}
                    className={`flex items-center space-x-1 px-3 py-2 rounded-lg font-medium transition-all duration-200 ${
                      selected?.option === 'shortlist'
                        ? 'bg-yellow-100 text-yellow-700 border border-yellow-300'
                        : 'bg-white text-gray-700 border border-gray-300 hover:bg-yellow-50'
                    }`}
                  >
                    {selected?.option === 'shortlist' ? <Check size={16} /> : <Heart size={16} />}
                    <span className="text-sm">Shortlist</span>
                  </button>

                  <button
                    onClick={() => updateCart(creator._id, 'collaborate')}
                    className={`flex items-center space-x-1 px-3 py-2 rounded-lg font-medium transition-all duration-200 ${
                      selected?.option === 'collaborate'
                        ? 'bg-blue-100 text-blue-700 border border-blue-300'
                        : 'bg-white text-gray-700 border border-gray-300 hover:bg-blue-50'
                    }`}
                  >
                    {selected?.option === 'collaborate' ? <Check size={16} /> : <Users size={16} />}
                    <span className="text-sm">Collaborate</span>
                  </button>

                  <button
                    onClick={() => updateCart(creator._id, 'hire')}
                    className={`flex items-center space-x-1 px-3 py-2 rounded-lg font-medium transition-all duration-200 ${
                      selected?.option === 'hire'
                        ? 'bg-green-100 text-green-700 border border-green-300'
                        : 'bg-white text-gray-700 border border-gray-300 hover:bg-green-50'
                    }`}
                  >
                    {selected?.option === 'hire' ? <Check size={16} /> : <Star size={16} />}
                    <span className="text-sm">Hire</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        {sorted.length === 0 && (
          <div className="text-center py-12">
            <div className="text-6xl mb-4">🔍</div>
            <h3 className="text-xl font-semibold text-gray-800 mb-2">No creators found</h3>
            <p className="text-gray-600">Try adjusting your search criteria or filters</p>
          </div>
        )}
      </main>
    </div>
  );
}
