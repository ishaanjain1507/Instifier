# Lightweight Instagram scraper - No Playwright/Browser dependencies!
import logging
import asyncio
import aiohttp
import json
import re
from datetime import datetime, timezone
from typing import Dict, Optional, List
import random

log = logging.getLogger(__name__)

class LightweightInstagramScraper:
    """Ultra-lightweight Instagram scraper using only HTTP requests"""
    
    def __init__(self):
        self.session = None
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        ]
    
    async def _get_session(self):
        """Get or create aiohttp session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=10),
                headers={'User-Agent': random.choice(self.user_agents)}
            )
        return self.session
    
    async def scrape_profile(self, username: str) -> Optional[Dict]:
        """Main scraping method - tries multiple lightweight approaches"""
        try:
            # Method 1: Try Instagram web page scraping
            data = await self._scrape_web_page(username)
            if data:
                return data
            
            # Method 2: Try alternative endpoints
            data = await self._scrape_alternative_methods(username)
            if data:
                return data
            
            # Method 3: Fallback to basic profile structure
            return await self._create_basic_profile(username)
            
        except Exception as e:
            log.error(f"Error scraping {username}: {e}")
            return await self._create_basic_profile(username)
    
    async def _scrape_web_page(self, username: str) -> Optional[Dict]:
        """Scrape Instagram web page for profile data"""
        try:
            session = await self._get_session()
            url = f"https://www.instagram.com/{username}/"
            
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    return self._extract_from_html(html, username)
                elif response.status == 404:
                    log.warning(f"Profile {username} not found (404)")
                    return None
                else:
                    log.warning(f"Instagram returned status {response.status} for {username}")
                    return None
                    
        except Exception as e:
            log.error(f"Web scraping failed for {username}: {e}")
            return None
    
    def _extract_from_html(self, html: str, username: str) -> Optional[Dict]:
        """Extract profile data from HTML"""
        try:
            # Method 1: Look for window._sharedData
            shared_data_pattern = r'window\._sharedData\s*=\s*({.+?});'
            match = re.search(shared_data_pattern, html)
            
            if match:
                try:
                    data = json.loads(match.group(1))
                    user_data = data.get('entry_data', {}).get('ProfilePage', [{}])[0]
                    
                    if user_data and 'graphql' in user_data:
                        user = user_data['graphql']['user']
                        return self._format_profile_data(user, 'web_shared_data')
                except json.JSONDecodeError:
                    pass
            
            # Method 2: Look for newer script tags with profile data
            script_pattern = r'<script type="application/ld\+json">(.+?)</script>'
            matches = re.findall(script_pattern, html, re.DOTALL)
            
            for script_content in matches:
                try:
                    data = json.loads(script_content)
                    if data.get('@type') == 'Person':
                        return self._format_profile_from_json_ld(data, username)
                except json.JSONDecodeError:
                    continue
            
            # Method 3: Basic HTML parsing for visible elements
            return self._extract_from_html_elements(html, username)
            
        except Exception as e:
            log.error(f"HTML extraction failed for {username}: {e}")
            return None
    
    def _format_profile_data(self, user_data: Dict, source: str) -> Dict:
        """Format user data into standard structure"""
        followers_count = user_data.get('edge_followed_by', {}).get('count', 0)
        following_count = user_data.get('edge_follow', {}).get('count', 0)
        posts_count = user_data.get('edge_owner_to_timeline_media', {}).get('count', 0)
        
        return {
            'username': user_data.get('username', ''),
            'full_name': user_data.get('full_name', ''),
            'followers_count': self._format_count(followers_count),
            'following_count': self._format_count(following_count),
            'posts_count': posts_count,
            'bio': user_data.get('biography', ''),
            'profile_pic_url': user_data.get('profile_pic_url_hd', ''),
            'verified': user_data.get('is_verified', False),
            'business_account': user_data.get('is_business_account', False),
            'category': user_data.get('category_name', ''),
            'external_url': user_data.get('external_url', ''),
            'scraped_at': datetime.now(timezone.utc).isoformat(),
            'source': source,
            'followers': followers_count,  # Keep numeric for calculations
            'engagement_rate': 0.0,  # Will be calculated separately
            'posts': []  # Lightweight version doesn't scrape posts
        }
    
    def _format_profile_from_json_ld(self, data: Dict, username: str) -> Dict:
        """Format profile data from JSON-LD structured data"""
        return {
            'username': username,
            'full_name': data.get('name', ''),
            'followers_count': '0',  # Not available in JSON-LD
            'following_count': '0',
            'posts_count': 0,
            'bio': data.get('description', ''),
            'profile_pic_url': data.get('image', ''),
            'verified': False,  # Not available
            'business_account': False,
            'category': '',
            'external_url': data.get('url', ''),
            'scraped_at': datetime.now(timezone.utc).isoformat(),
            'source': 'json_ld',
            'followers': 0,
            'engagement_rate': 0.0,
            'posts': []
        }
    
    def _extract_from_html_elements(self, html: str, username: str) -> Dict:
        """Extract basic info from HTML elements"""
        # Look for meta tags and basic elements
        full_name_pattern = r'<title>([^|]+)\s*\|?\s*Instagram</title>'
        match = re.search(full_name_pattern, html)
        full_name = match.group(1).strip() if match else username
        
        # Look for follower count in meta description
        desc_pattern = r'<meta name="description" content="([^"]+)"'
        desc_match = re.search(desc_pattern, html)
        description = desc_match.group(1) if desc_match else ''
        
        return {
            'username': username,
            'full_name': full_name,
            'followers_count': '0',
            'following_count': '0',
            'posts_count': 0,
            'bio': description,
            'profile_pic_url': '',
            'verified': 'verified' in html.lower(),
            'business_account': 'business' in html.lower(),
            'category': '',
            'external_url': '',
            'scraped_at': datetime.now(timezone.utc).isoformat(),
            'source': 'html_elements',
            'followers': 0,
            'engagement_rate': 0.0,
            'posts': []
        }
    
    async def _scrape_alternative_methods(self, username: str) -> Optional[Dict]:
        """Try alternative lightweight scraping methods"""
        try:
            # This is where you could add API-based services if needed
            # For now, return None to fallback to basic profile
            return None
        except Exception as e:
            log.error(f"Alternative methods failed for {username}: {e}")
            return None
    
    async def _create_basic_profile(self, username: str) -> Dict:
        """Create a basic profile structure when scraping fails"""
        return {
            'username': username,
            'full_name': username.replace('_', ' ').title(),
            'followers_count': '0',
            'following_count': '0',
            'posts_count': 0,
            'bio': 'Profile information unavailable',
            'profile_pic_url': '',
            'verified': False,
            'business_account': False,
            'category': 'Unknown',
            'external_url': '',
            'scraped_at': datetime.now(timezone.utc).isoformat(),
            'source': 'fallback',
            'followers': 0,
            'engagement_rate': 0.0,
            'posts': [],
            'status': 'limited_data'
        }
    
    def _format_count(self, count: int) -> str:
        """Format follower count to human readable string"""
        if count >= 1000000:
            return f"{count/1000000:.1f}M"
        elif count >= 1000:
            return f"{count/1000:.1f}K"
        else:
            return str(count)
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.close()

# Shared instance
_scraper = LightweightInstagramScraper()

async def scrape_profile(username: str) -> Optional[Dict]:
    """Main scraping function - drop-in replacement for heavy scraper"""
    try:
        result = await _scraper.scrape_profile(username)
        log.info(f"Scraped profile {username} using lightweight method: {result.get('source') if result else 'failed'}")
        return result
    except Exception as e:
        log.error(f"Lightweight scraping failed for {username}: {e}")
        return await _scraper._create_basic_profile(username)

# Cleanup function for app shutdown
async def cleanup_scraper():
    """Clean up resources"""
    await _scraper.close()
