'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import NotificationCenter from '@/components/NotificationCenter';
import { 
  Users, 
  ShoppingCart, 
  Heart, 
  Settings, 
  LogOut, 
  TrendingUp,
  User,
  Star,
  Clock,
  Activity
} from 'lucide-react';

interface UserData {
  email: string;
  name?: string;
  is_admin?: boolean;
}

interface DashboardStats {
  total_creators: number;
  cart_items: number;
  favorites: number;
  recent_activity: number;
}

export default function DashboardPage() {
  const [userData, setUserData] = useState<UserData | null>(null);
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  useEffect(() => {
    const fetchDashboardData = async () => {
      const token = localStorage.getItem('token');
      if (!token) {
        setErr('Not logged in');
        setLoading(false);
        window.location.href = '/auth/login';
        return;
      }

      try {
        // Fetch user data
        const userRes = await fetch(`${base}/auth/me`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        if (!userRes.ok) throw new Error(`HTTP ${userRes.status}`);
        const userData = await userRes.json();
        setUserData(userData);

        // Fetch dashboard stats
        try {
          const statsRes = await fetch(`${base}/dashboard/stats`, {
            headers: { Authorization: `Bearer ${token}` }
          });
          if (statsRes.ok) {
            const statsData = await statsRes.json();
            setStats(statsData);
          }
        } catch (e) {
          // Stats endpoint might not exist, that's okay
          console.log('Stats endpoint not available');
        }

      } catch (e: any) {
        console.error('Failed to fetch dashboard data:', e);
        setErr('Unable to load dashboard');
      } finally {
        setLoading(false);
      }
    };

    fetchDashboardData();
  }, [base]);

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = '/auth/login';
  };

  if (loading) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-indigo-50 via-blue-50 to-cyan-100">
      <div className="bg-white/90 backdrop-blur-sm rounded-3xl shadow-2xl px-8 py-10 max-w-md w-full text-center border border-white/20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
        <span className="text-blue-700 text-lg font-semibold">Loading your dashboard…</span>
      </div>
    </main>
  );

  if (err) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-red-50 to-pink-100">
      <div className="bg-white/90 backdrop-blur-sm rounded-3xl shadow-2xl px-8 py-10 max-w-md w-full text-center border border-white/20">
        <div className="text-red-500 text-6xl mb-4">⚠️</div>
        <span className="text-red-600 text-lg font-semibold">Error: {err}</span>
        <button 
          onClick={() => window.location.reload()} 
          className="mt-4 px-6 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors"
        >
          Retry
        </button>
      </div>
    </main>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-blue-50 to-cyan-100">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-sm border-b border-white/20 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <h1 className="text-2xl font-bold text-gray-800">Instifier</h1>
            </div>
            
            <div className="flex items-center space-x-4">
              <NotificationCenter />
              
              <div className="relative group">
                <button className="flex items-center space-x-2 p-2 rounded-full hover:bg-gray-100 transition-colors">
                  <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full flex items-center justify-center">
                    <User size={18} className="text-white" />
                  </div>
                  <span className="text-gray-700 font-medium hidden sm:block">
                    {userData?.name || userData?.email?.split('@')[0] || 'User'}
                  </span>
                </button>
                
                {/* Dropdown Menu */}
                <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-gray-200 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 z-10">
                  <div className="py-1">
                    <Link href="/profile" className="flex items-center px-4 py-2 text-gray-700 hover:bg-gray-100 transition-colors">
                      <Settings size={16} className="mr-2" />
                      Settings
                    </Link>
                    <button 
                      onClick={handleLogout}
                      className="flex items-center w-full text-left px-4 py-2 text-gray-700 hover:bg-gray-100 transition-colors"
                    >
                      <LogOut size={16} className="mr-2" />
                      Logout
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Welcome Section */}
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-gray-800 mb-2">
            Welcome back, {userData?.name || userData?.email?.split('@')[0] || 'User'}! 👋
          </h2>
          <p className="text-gray-600">
            Discover amazing creators and manage your collaborations
          </p>
          {userData?.is_admin && (
            <div className="mt-2 inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-purple-100 text-purple-800">
              <Star size={14} className="mr-1" />
              Admin Access
            </div>
          )}
        </div>

        {/* Stats Cards */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-white/20 shadow-lg">
              <div className="flex items-center">
                <div className="p-3 rounded-full bg-blue-100">
                  <Users className="w-6 h-6 text-blue-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Total Creators</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.total_creators}</p>
                </div>
              </div>
            </div>

            <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-white/20 shadow-lg">
              <div className="flex items-center">
                <div className="p-3 rounded-full bg-green-100">
                  <ShoppingCart className="w-6 h-6 text-green-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Cart Items</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.cart_items}</p>
                </div>
              </div>
            </div>

            <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-white/20 shadow-lg">
              <div className="flex items-center">
                <div className="p-3 rounded-full bg-red-100">
                  <Heart className="w-6 h-6 text-red-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Favorites</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.favorites}</p>
                </div>
              </div>
            </div>

            <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-white/20 shadow-lg">
              <div className="flex items-center">
                <div className="p-3 rounded-full bg-purple-100">
                  <Activity className="w-6 h-6 text-purple-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Recent Activity</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.recent_activity}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Action Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
          <Link 
            href="/creators" 
            className="group bg-white/80 backdrop-blur-sm rounded-2xl p-8 border border-white/20 shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-105"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="p-4 rounded-2xl bg-gradient-to-r from-blue-500 to-cyan-500 group-hover:from-blue-600 group-hover:to-cyan-600 transition-all duration-300">
                <Users className="w-8 h-8 text-white" />
              </div>
              <TrendingUp className="w-6 h-6 text-gray-400 group-hover:text-blue-500 transition-colors" />
            </div>
            <h3 className="text-xl font-bold text-gray-800 mb-2">Discover Creators</h3>
            <p className="text-gray-600">Browse and connect with amazing content creators</p>
          </Link>

          <Link 
            href="/cart" 
            className="group bg-white/80 backdrop-blur-sm rounded-2xl p-8 border border-white/20 shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-105"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="p-4 rounded-2xl bg-gradient-to-r from-green-500 to-emerald-500 group-hover:from-green-600 group-hover:to-emerald-600 transition-all duration-300">
                <ShoppingCart className="w-8 h-8 text-white" />
              </div>
              <Clock className="w-6 h-6 text-gray-400 group-hover:text-green-500 transition-colors" />
            </div>
            <h3 className="text-xl font-bold text-gray-800 mb-2">My Cart</h3>
            <p className="text-gray-600">Review your selected creators and collaborations</p>
          </Link>

          <Link 
            href="/favorites" 
            className="group bg-white/80 backdrop-blur-sm rounded-2xl p-8 border border-white/20 shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-105"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="p-4 rounded-2xl bg-gradient-to-r from-red-500 to-pink-500 group-hover:from-red-600 group-hover:to-pink-600 transition-all duration-300">
                <Heart className="w-8 h-8 text-white" />
              </div>
              <Star className="w-6 h-6 text-gray-400 group-hover:text-red-500 transition-colors" />
            </div>
            <h3 className="text-xl font-bold text-gray-800 mb-2">Favorites</h3>
            <p className="text-gray-600">Your saved creators and preferred collaborators</p>
          </Link>
        </div>

        {/* Admin Panel Access */}
        {userData?.is_admin && (
          <div className="bg-gradient-to-r from-purple-500 to-indigo-600 rounded-2xl p-8 text-white shadow-xl">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-2xl font-bold mb-2">Admin Panel</h3>
                <p className="text-purple-100 mb-4">
                  Manage users, creators, and platform settings
                </p>
                <Link 
                  href="/admin" 
                  className="inline-flex items-center px-6 py-3 bg-white text-purple-600 font-semibold rounded-lg hover:bg-gray-100 transition-colors"
                >
                  <Settings className="w-5 h-5 mr-2" />
                  Access Admin Panel
                </Link>
              </div>
              <div className="hidden md:block">
                <div className="w-24 h-24 bg-white/10 rounded-full flex items-center justify-center">
                  <Settings className="w-12 h-12 text-white/80" />
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
