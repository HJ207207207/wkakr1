import requests
from bs4 import BeautifulSoup
import re
import json
from urllib.parse import urljoin, urlparse
import time

class GGCVideoExtractor:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
    
    def extract_video_info(self, url):
        """Extract video URL and title from GGC page"""
        try:
            # Get the page content
            response = self.session.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract title
            title = None
            title_elem = soup.find('h4', class_='tit') or soup.find('h3', class_='tit') or soup.find('title')
            if title_elem:
                title = title_elem.text.strip()
            
            # Extract board number from URL
            board_number = None
            match = re.search(r'[?&]idx=(\d+)', url)
            if match:
                board_number = match.group(1)
            
            # Extract member name
            member_name = None
            member_elem = soup.find('span', string=re.compile(r'의원'))
            if member_elem:
                member_name = member_elem.text.strip()
            else:
                # Try to find in title
                if title:
                    match = re.search(r'([가-힣]+)\s*의원', title)
                    if match:
                        member_name = match.group(1) + ' 의원'
            
            # Find video URL in scripts
            video_url = None
            scripts = soup.find_all('script')
            
            for script in scripts:
                if script.string:
                    # Look for jwplayer setup
                    if 'jwplayer' in script.string:
                        # Extract file URL
                        match = re.search(r'file["\']?\s*:\s*["\']([^"\'\']+)["\']', script.string)
                        if match:
                            video_url = match.group(1)
                            break
                    
                    # Look for direct video URL
                    match = re.search(r'https?://[^\s"]+\.mp4', script.string)
                    if match:
                        video_url = match.group(0)
                        break
            
            # If video URL is relative, make it absolute
            if video_url and not video_url.startswith('http'):
                video_url = urljoin(url, video_url)
            
            # If still no video URL, try iframe
            if not video_url:
                iframe = soup.find('iframe')
                if iframe and iframe.get('src'):
                    iframe_url = urljoin(url, iframe['src'])
                    # Get iframe content
                    iframe_response = self.session.get(iframe_url)
                    iframe_soup = BeautifulSoup(iframe_response.text, 'html.parser')
                    
                    # Search for video in iframe
                    scripts = iframe_soup.find_all('script')
                    for script in scripts:
                        if script.string and 'mp4' in script.string:
                            match = re.search(r'https?://[^\s"]+\.mp4', script.string)
                            if match:
                                video_url = match.group(0)
                                break
            
            print(f"Extracted video URL: {video_url}")
            print(f"Title: {title}")
            print(f"Board number: {board_number}")
            print(f"Member name: {member_name}")
            
            return video_url, title, board_number, member_name
            
        except Exception as e:
            print(f"Error extracting video info: {e}")
            return None, None, None, None
    
    def download_video(self, video_url, output_path):
        """Download video from URL"""
        try:
            response = self.session.get(video_url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            print(f"\rDownloading: {progress:.1f}%", end='', flush=True)
            
            print("\nDownload complete!")
            return True
            
        except Exception as e:
            print(f"Error downloading video: {e}")
            return False

if __name__ == "__main__":
    # Test
    extractor = GGCVideoExtractor()
    test_url = "https://www.ggc.go.kr/site/main/vod/play?idx=2431470&cate_idx=163"
    video_url, title, board_number, member_name = extractor.extract_video_info(test_url)
    print(f"\nVideo URL: {video_url}")
    print(f"Title: {title}")
    print(f"Board Number: {board_number}")
    print(f"Member Name: {member_name}")