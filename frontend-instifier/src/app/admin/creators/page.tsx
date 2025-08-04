'use client'

import { useEffect, useState, useRef } from 'react'
import { useImageCache } from '@/hooks/useImageCache'
import ConfirmationModal from '../../../components/ConfirmationModal'

interface Creator {
  _id: string
  username: string
  follower_count: number
  profile_pic_url?: string
  price_2_story?: number
  price_reel_story?: number
}

export default function AdminCreatorsPage() {
  const [creators, setCreators] = useState<Creator[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const fileInputRef = useRef<HTMLInputElement>(null)
  
  // Confirmation modal state
  const [confirmModal, setConfirmModal] = useState<{
    isOpen: boolean;
    creator: Creator | null;
    type: string;
    requiredText: string;
  }>({
    isOpen: false,
    creator: null,
    type: '',
    requiredText: ''
  })
  
  const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

  const imageMap = useImageCache(creators)

  useEffect(() => {
    const fetchCreators = async () => {
      const token = localStorage.getItem('token')
      try {
        const res = await fetch(`${base}/admin/creators`, {
          headers: { Authorization: `Bearer ${token}` },
        })
        const data = await res.json()
        if (Array.isArray(data)) setCreators(data)
        else setError('Unexpected server response')
      } catch {
        setError('Failed to load creators')
      } finally {
        setLoading(false)
      }
    }
    fetchCreators()
  }, [base])

  const handleEdit = async (id: string, updates: Partial<Creator>) => {
    const token = localStorage.getItem('token')
    const res = await fetch(`${base}/admin/creators/${id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(updates),
    })
    if (res.ok) {
      setCreators(prev =>
        prev.map(c => (c._id === id ? { ...c, ...updates } : c))
      )
    } else {
      alert('Failed to update')
    }
  }

  const handleDelete = async (creator: Creator) => {
    setConfirmModal({
      isOpen: true,
      type: 'delete',
      creator: creator,
      requiredText: 'CONFIRM_DELETE'
    })
  }

  const confirmDelete = async () => {
    if (!confirmModal.creator) return

    try {
      const token = localStorage.getItem('token')
      const url = new URL(`${base}/admin/creators/${confirmModal.creator._id}`)
      url.searchParams.append('confirmation', 'CONFIRM_DELETE')

      const res = await fetch(url.toString(), {
        method: 'DELETE',
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })

      if (res.ok) {
        setCreators(prev => prev.filter(c => c._id !== confirmModal.creator!._id))
        setConfirmModal({ isOpen: false, type: '', creator: null, requiredText: '' })
        alert('Creator deleted successfully')
      } else {
        const errorData = await res.json()
        alert(`Failed to delete creator: ${errorData.detail || 'Unknown error'}`)
      }
    } catch {
      alert('Error deleting creator')
    }
  }

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const token = localStorage.getItem('token')
    const formData = new FormData()
    formData.append('file', file)
    const res = await fetch(`${base}/admin/creators/upload-excel`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    })
    if (res.ok) {
      alert('Upload successful')
      location.reload()
    } else {
      const text = await res.text()
      alert('Upload failed: ' + text)
    }
  }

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
if (!Array.isArray(creators))
  return (
    <main className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100">
      <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-md w-full text-center">
        <span className="text-red-600 text-lg font-semibold">Unexpected response format</span>
      </div>
    </main>
  );

return (
  <main className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-blue-50 to-cyan-100 p-4">
    <div className="bg-white/80 rounded-2xl shadow-xl px-8 py-10 max-w-4xl w-full">
      <h1 className="text-3xl md:text-4xl font-extrabold mb-8 text-blue-900 tracking-tight drop-shadow-sm text-center">Admin: Manage Creators</h1>

      <div className="flex flex-col md:flex-row md:items-center md:justify-between mb-8 gap-4">
        <button
          onClick={() => fileInputRef.current?.click()}
          className="px-6 py-3 rounded-lg bg-gradient-to-r from-blue-600 to-cyan-500 text-white font-semibold shadow hover:from-blue-700 hover:to-cyan-600 transition-all"
        >
          Upload Creators (Excel)
        </button>
        <input
          type="file"
          accept=".xls,.xlsx"
          ref={fileInputRef}
          onChange={handleFileUpload}
          className="hidden"
        />
      </div>

      <ul className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {creators.map(c => (
          <li key={c._id} className="bg-gray-50 rounded-xl shadow p-6 flex items-center gap-5">
            <img
              src={imageMap[c._id] ?? 'https://via.placeholder.com/64'}
              alt={c.username}
              className="w-16 h-16 rounded-full border-2 border-blue-200 shadow"
              onError={e => {
                e.currentTarget.src = 'https://via.placeholder.com/64'
              }}
            />
            <div className="flex-1">
              <div className="flex justify-between items-center">
                <a
                  href={`https://instagram.com/${c.username}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-bold text-lg text-blue-700 hover:underline"
                >
                  {c.username}
                </a>
                <span className="text-sm text-gray-500">
                  Followers: {(c.follower_count || 0).toLocaleString()}
                </span>
              </div>
              <div className="flex flex-col md:flex-row gap-4 mt-3">
                <label className="flex items-center gap-2">
                  <span className="font-semibold text-blue-800">2 Story ₹</span>
                  <input
                    type="number"
                    defaultValue={c.price_2_story || 0}
                    onBlur={e =>
                      handleEdit(c._id, {
                        price_2_story: Number(e.target.value),
                      })
                    }
                    className="border px-2 py-1 rounded w-24 focus:ring-2 focus:ring-blue-400"
                  />
                </label>
                <label className="flex items-center gap-2">
                  <span className="font-semibold text-cyan-800">Reel + Story ₹</span>
                  <input
                    type="number"
                    defaultValue={c.price_reel_story || 0}
                    onBlur={e =>
                      handleEdit(c._id, {
                        price_reel_story: Number(e.target.value),
                      })
                    }
                    className="border px-2 py-1 rounded w-32 focus:ring-2 focus:ring-cyan-400"
                  />
                </label>
                <button
                  onClick={() => handleDelete(c)}
                  className="px-3 py-1 bg-red-500 text-white rounded hover:bg-red-600 transition-colors text-sm font-medium"
                >
                  Delete
                </button>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>

    {/* Confirmation Modal */}
    <ConfirmationModal
      isOpen={confirmModal.isOpen}
      onClose={() => setConfirmModal({ isOpen: false, type: '', creator: null, requiredText: '' })}
      onConfirm={confirmDelete}
      title="Delete Creator"
      message={
        confirmModal.creator
          ? `Are you sure you want to delete creator "${confirmModal.creator.username}"? This action cannot be undone.`
          : ''
      }
      requireTyping="CONFIRM_DELETE"
      type="danger"
    />
  </main>
);
}
