'use client';

import { useEffect, useState } from 'react';
import { 
  Users, 
  Shield, 
  ShieldOff, 
  Trash2, 
  Ban, 
  UserCheck, 
  Calendar,
  Mail,
  Search,
  Filter,
  MoreVertical,
  AlertTriangle
} from 'lucide-react';
import ConfirmationModal from '../../../components/ConfirmationModal';

interface User {
  _id: string;
  email: string;
  name: string;
  is_admin: boolean;
  is_banned?: boolean;
  ban_reason?: string;
  created_at: string;
  last_login?: string;
  auth_provider?: string;
}

export default function AdminUsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState<'all' | 'admin' | 'banned' | 'regular'>('all');
  
  // Modal states
  const [confirmModal, setConfirmModal] = useState<{
    isOpen: boolean;
    type: 'delete' | 'ban' | 'unban' | 'promote' | 'demote' | null;
    user: User | null;
    title: string;
    message: string;
    requireTyping?: string;
  }>({
    isOpen: false,
    type: null,
    user: null,
    title: '',
    message: ''
  });

  const [banReason, setBanReason] = useState('');

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    const token = localStorage.getItem('token');
    try {
      const res = await fetch(`${base}/admin/users`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (Array.isArray(data)) {
        setUsers(data);
      } else {
        setError('Unexpected server response');
      }
    } catch {
      setError('Failed to load users');
    } finally {
      setLoading(false);
    }
  };

  const filteredUsers = users.filter(user => {
    const matchesSearch = user.email.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         user.name.toLowerCase().includes(searchTerm.toLowerCase());
    
    switch (filterType) {
      case 'admin':
        return matchesSearch && user.is_admin;
      case 'banned':
        return matchesSearch && user.is_banned;
      case 'regular':
        return matchesSearch && !user.is_admin && !user.is_banned;
      default:
        return matchesSearch;
    }
  });

  const openConfirmModal = (
    type: 'delete' | 'ban' | 'unban' | 'promote' | 'demote',
    user: User
  ) => {
    let title, message, requireTyping;

    switch (type) {
      case 'delete':
        title = 'Delete User Account';
        message = `Are you sure you want to permanently delete ${user.email}? This action cannot be undone and will remove all their data including orders and cart items.`;
        requireTyping = 'CONFIRM_DELETE';
        break;
      case 'ban':
        title = 'Ban User';
        message = `Are you sure you want to ban ${user.email}? They will no longer be able to log in or access the platform.`;
        break;
      case 'unban':
        title = 'Unban User';
        message = `Are you sure you want to unban ${user.email}? They will regain access to the platform.`;
        break;
      case 'promote':
        title = 'Promote to Admin';
        message = `Are you sure you want to promote ${user.email} to admin? They will gain full administrative privileges.`;
        requireTyping = 'CONFIRM_PROMOTE';
        break;
      case 'demote':
        title = 'Demote Admin';
        message = `Are you sure you want to remove admin privileges from ${user.email}? They will become a regular user.`;
        requireTyping = 'CONFIRM_DEMOTE';
        break;
    }

    setConfirmModal({
      isOpen: true,
      type,
      user,
      title,
      message,
      requireTyping
    });
  };

  const handleConfirmAction = async () => {
    if (!confirmModal.user || !confirmModal.type) return;

    const token = localStorage.getItem('token');
    const { user, type } = confirmModal;

    try {
      let url = `${base}/admin/users/${user._id}`;
      let method = 'PUT';
      let params = new URLSearchParams();

      switch (type) {
        case 'delete':
          method = 'DELETE';
          params.append('confirmation', 'CONFIRM_DELETE');
          break;
        case 'ban':
          url += '/ban';
          if (!banReason.trim()) {
            setError('Ban reason is required');
            return;
          }
          params.append('ban_reason', banReason);
          break;
        case 'unban':
          url += '/unban';
          break;
        case 'promote':
          url += '/promote-admin';
          method = 'POST';
          params.append('confirmation', 'CONFIRM_PROMOTE');
          break;
        case 'demote':
          url += '/demote-admin';
          method = 'POST';
          params.append('confirmation', 'CONFIRM_DEMOTE');
          break;
      }

      const fullUrl = `${url}?${params.toString()}`;
      const res = await fetch(fullUrl, {
        method,
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!res.ok) {
        const errorData = await res.json();
        throw new Error(errorData.detail || 'Action failed');
      }

      // Refresh users list
      await fetchUsers();
      
      // Reset states
      setConfirmModal({
        isOpen: false,
        type: null,
        user: null,
        title: '',
        message: ''
      });
      setBanReason('');
      setError('');

    } catch (err: any) {
      setError(err.message || 'Action failed');
    }
  };

  const closeModal = () => {
    setConfirmModal({
      isOpen: false,
      type: null,
      user: null,
      title: '',
      message: ''
    });
    setBanReason('');
  };

  const formatDate = (dateString: string) => {
    if (!dateString || dateString === 'Never') return 'Never';
    return new Date(dateString).toLocaleDateString();
  };

  if (loading) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-md w-full text-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
        <span className="text-blue-700 text-lg font-semibold">Loading users...</span>
      </div>
    </main>
  );

  if (error) return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-md w-full text-center">
        <AlertTriangle className="h-8 w-8 text-red-600 mx-auto mb-4" />
        <span className="text-red-600 text-lg font-semibold">{error}</span>
      </div>
    </main>
  );

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-cyan-100 p-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="bg-white/80 rounded-2xl shadow-xl p-6 mb-6">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center space-x-3">
              <Users className="h-8 w-8 text-blue-600" />
              <div>
                <h1 className="text-3xl font-extrabold text-blue-900">User Management</h1>
                <p className="text-gray-600">Manage user accounts, permissions, and access</p>
              </div>
            </div>
            <div className="text-sm text-gray-500">
              Total Users: {users.length}
            </div>
          </div>

          {/* Search and Filters */}
          <div className="flex flex-col md:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
              <input
                type="text"
                placeholder="Search users by email or name..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 pr-4 py-2 w-full border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
            <div className="relative">
              <Filter className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
              <select
                value={filterType}
                onChange={(e) => setFilterType(e.target.value as any)}
                className="pl-10 pr-8 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="all">All Users</option>
                <option value="admin">Admins</option>
                <option value="regular">Regular Users</option>
                <option value="banned">Banned Users</option>
              </select>
            </div>
          </div>
        </div>

        {/* Users Table */}
        <div className="bg-white/80 rounded-2xl shadow-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    User
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Role
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Joined
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Last Login
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {filteredUsers.map((user) => (
                  <tr key={user._id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        <div className="flex-shrink-0 h-10 w-10">
                          <div className="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
                            <Mail className="h-5 w-5 text-blue-600" />
                          </div>
                        </div>
                        <div className="ml-4">
                          <div className="text-sm font-medium text-gray-900">{user.name}</div>
                          <div className="text-sm text-gray-500">{user.email}</div>
                          {user.auth_provider && (
                            <div className="text-xs text-gray-400">via {user.auth_provider}</div>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        {user.is_admin ? (
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                            <Shield className="h-3 w-3 mr-1" />
                            Admin
                          </span>
                        ) : (
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                            <Users className="h-3 w-3 mr-1" />
                            User
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {user.is_banned ? (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                          <Ban className="h-3 w-3 mr-1" />
                          Banned
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                          <UserCheck className="h-3 w-3 mr-1" />
                          Active
                        </span>
                      )}
                      {user.is_banned && user.ban_reason && (
                        <div className="text-xs text-red-600 mt-1">{user.ban_reason}</div>
                      )}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      <div className="flex items-center">
                        <Calendar className="h-4 w-4 mr-1" />
                        {formatDate(user.created_at)}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {formatDate(user.last_login || 'Never')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                      <div className="flex items-center space-x-2">
                        {user.is_banned ? (
                          <button
                            onClick={() => openConfirmModal('unban', user)}
                            className="text-green-600 hover:text-green-900 p-1 rounded hover:bg-green-100"
                            title="Unban user"
                          >
                            <UserCheck className="h-4 w-4" />
                          </button>
                        ) : (
                          <button
                            onClick={() => openConfirmModal('ban', user)}
                            className="text-yellow-600 hover:text-yellow-900 p-1 rounded hover:bg-yellow-100"
                            title="Ban user"
                          >
                            <Ban className="h-4 w-4" />
                          </button>
                        )}

                        {user.is_admin ? (
                          <button
                            onClick={() => openConfirmModal('demote', user)}
                            className="text-orange-600 hover:text-orange-900 p-1 rounded hover:bg-orange-100"
                            title="Remove admin privileges"
                          >
                            <ShieldOff className="h-4 w-4" />
                          </button>
                        ) : (
                          <button
                            onClick={() => openConfirmModal('promote', user)}
                            className="text-blue-600 hover:text-blue-900 p-1 rounded hover:bg-blue-100"
                            title="Promote to admin"
                          >
                            <Shield className="h-4 w-4" />
                          </button>
                        )}

                        {!user.is_admin && (
                          <button
                            onClick={() => openConfirmModal('delete', user)}
                            className="text-red-600 hover:text-red-900 p-1 rounded hover:bg-red-100"
                            title="Delete user"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {filteredUsers.length === 0 && (
            <div className="text-center py-8">
              <Users className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-500">No users found matching your criteria.</p>
            </div>
          )}
        </div>
      </div>

      {/* Confirmation Modal */}
      <ConfirmationModal
        isOpen={confirmModal.isOpen}
        onClose={closeModal}
        onConfirm={handleConfirmAction}
        title={confirmModal.title}
        message={confirmModal.message}
        type={confirmModal.type === 'delete' ? 'danger' : confirmModal.type === 'ban' ? 'warning' : 'info'}
        requireTyping={confirmModal.requireTyping}
        confirmText={
          confirmModal.type === 'delete' ? 'Delete User' :
          confirmModal.type === 'ban' ? 'Ban User' :
          confirmModal.type === 'unban' ? 'Unban User' :
          confirmModal.type === 'promote' ? 'Promote to Admin' :
          confirmModal.type === 'demote' ? 'Remove Admin' : 'Confirm'
        }
      />

      {/* Ban Reason Modal */}
      {confirmModal.type === 'ban' && confirmModal.isOpen && (
        <div className="fixed inset-0 z-60 overflow-y-auto">
          <div className="flex min-h-full items-end justify-center p-4 text-center sm:items-center sm:p-0">
            <div className="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" />
            <div className="relative transform overflow-hidden rounded-lg bg-white px-4 pb-4 pt-5 text-left shadow-xl transition-all sm:my-8 sm:w-full sm:max-w-sm sm:p-6">
              <div>
                <h3 className="text-lg font-medium leading-6 text-gray-900 mb-4">
                  Ban Reason Required
                </h3>
                <textarea
                  value={banReason}
                  onChange={(e) => setBanReason(e.target.value)}
                  placeholder="Enter reason for banning this user..."
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  rows={3}
                />
              </div>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
