'use client'

import { useEffect, useState, useRef } from 'react'
import { useImageCache } from '@/hooks/useImageCache'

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

  if (loading) return <p className="p-4">Loading…</p>
  if (error) return <p className="p-4 text-red-600">{error}</p>
  if (!Array.isArray(creators))
    return <p className="p-4 text-red-600">Unexpected response format</p>

  return (
    <main className="p-6">
      <h1 className="text-2xl font-bold mb-4">Admin: Manage Creators</h1>

      <div className="mb-6">
        <button
          onClick={() => fileInputRef.current?.click()}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
        >
          Choose File (Excel)
        </button>
        <input
          type="file"
          accept=".xls,.xlsx"
          ref={fileInputRef}
          onChange={handleFileUpload}
          className="hidden"
        />
      </div>

      <ul className="divide-y">
        {creators.map(c => (
          <li key={c._id} className="py-4 flex items-center space-x-4">
            <img
              src={imageMap[c._id] ?? 'https://via.placeholder.com/48'}
              alt={c.username}
              className="w-12 h-12 rounded-full flex-shrink-0"
              onError={e => {
                e.currentTarget.src = 'https://via.placeholder.com/48'
              }}
            />

            <div className="flex-1">
              <div className="flex justify-between items-center">
                <span className="font-medium">{c.username}</span>
                <span className="text-sm text-gray-500">
                  Followers: {c.follower_count.toLocaleString()}
                </span>
              </div>
              <div className="flex gap-4 mt-2">
                <label className="flex items-center gap-2">
                  2 Story ₹
                  <input
                    type="number"
                    defaultValue={c.price_2_story || 0}
                    onBlur={e =>
                      handleEdit(c._id, {
                        price_2_story: Number(e.target.value),
                      })
                    }
                    className="border px-2 py-1 rounded w-24"
                  />
                </label>
                <label className="flex items-center gap-2">
                  Reel + Story ₹
                  <input
                    type="number"
                    defaultValue={c.price_reel_story || 0}
                    onBlur={e =>
                      handleEdit(c._id, {
                        price_reel_story: Number(e.target.value),
                      })
                    }
                    className="border px-2 py-1 rounded w-32"
                  />
                </label>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </main>
  )
}
