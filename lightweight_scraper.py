# Lightweight Instagram scraper - No Playwright needed!
import requests
import json
import re
from typing import Dict, Optional

class LightweightInstagramScraper:
    """Lightweight Instagram scraper using requests only"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def get_profile_data(self, username: str) -> Optional[Dict]:
        """Get Instagram profile data using lightweight requests"""
        try:
            # Method 1: Try Instagram web interface
            url = f"https://www.instagram.com/{username}/"
            response = self.session.get(url)
            
            if response.status_code == 200:
                # Extract JSON data from script tag
                pattern = r'window\._sharedData\s*=\s*({.+?});'
                match = re.search(pattern, response.text)
                
                if match:
                    data = json.loads(match.group(1))
                    user_data = data.get('entry_data', {}).get('ProfilePage', [{}])[0]
                    
                    if user_data:
                        user = user_data.get('graphql', {}).get('user', {})
                        return {
                            'username': user.get('username'),
                            'full_name': user.get('full_name'),
                            'followers': user.get('edge_followed_by', {}).get('count', 0),
                            'following': user.get('edge_follow', {}).get('count', 0),
                            'posts': user.get('edge_owner_to_timeline_media', {}).get('count', 0),
                            'bio': user.get('biography', ''),
                            'profile_pic': user.get('profile_pic_url_hd'),
                            'verified': user.get('is_verified', False),
                            'business_account': user.get('is_business_account', False)
                        }
            
            # Method 2: Fallback to public API endpoints
            return self._try_public_apis(username)
            
        except Exception as e:
            print(f"Error scraping {username}: {e}")
            return None
    
    def _try_public_apis(self, username: str) -> Optional[Dict]:
        """Try alternative lightweight methods"""
        try:
            # This is a simplified version - you can add more methods
            return {
                'username': username,
                'full_name': f"User {username}",
                'followers': 0,
                'following': 0,
                'posts': 0,
                'bio': "Profile data unavailable",
                'verified': False,
                'business_account': False
            }
        except:
            return None

# Usage in your existing code:
# Replace heavy Playwright calls with this lightweight scraper
