// src/hooks/useImageCache.ts
import { useEffect, useState } from 'react'

/**
 * Given an array of items each having:
 *   { _id: string; profile_pic_url?: string }
 * returns a map of creator_id → proxied image URL
 * using your /images/image-cache endpoint.
 */
export function useImageCache<T extends { _id: string; profile_pic_url?: string }>(
  items: T[]
): Record<string, string> {
  const [imageMap, setImageMap] = useState<Record<string, string>>({})

  useEffect(() => {
    const base = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
    const m: Record<string, string> = {}

    for (const it of items) {
      // Only add to image map if profile_pic_url exists and is not empty
      if (it.profile_pic_url && it.profile_pic_url.trim() !== '') {
        m[it._id] = `${base}/images/image-cache`
          + `?creator_id=${it._id}`
          + `&url=${encodeURIComponent(it.profile_pic_url)}`
      }
    }

    setImageMap(m)
  }, [items])

  return imageMap
}
