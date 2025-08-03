import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
import os

class CacheManager:
    def __init__(self, cache_dir='cache', expire_days=7):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.expire_days = expire_days
        self.cache_index_file = self.cache_dir / 'cache_index.json'
        self.cache_index = self._load_cache_index()
    
    def _load_cache_index(self):
        """Load cache index from file"""
        if self.cache_index_file.exists():
            with open(self.cache_index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _save_cache_index(self):
        """Save cache index to file"""
        with open(self.cache_index_file, 'w', encoding='utf-8') as f:
            json.dump(self.cache_index, f, ensure_ascii=False, indent=2)
    
    def _get_url_hash(self, url):
        """Generate hash for URL"""
        return hashlib.md5(url.encode()).hexdigest()
    
    def get_cached_result(self, url):
        """Get cached result if exists and not expired"""
        url_hash = self._get_url_hash(url)
        
        if url_hash in self.cache_index:
            cache_entry = self.cache_index[url_hash]
            cached_time = datetime.fromisoformat(cache_entry['timestamp'])
            
            # Check if cache is expired
            if datetime.now() - cached_time < timedelta(days=self.expire_days):
                # Check if files exist
                job_id = cache_entry['job_id']
                txt_file = Path(cache_entry['txt_path'])
                
                if txt_file.exists():
                    print(f"[Cache] Hit! Using cached result for URL: {url}")
                    return {
                        'job_id': job_id,
                        'cached': True,
                        'cached_time': cached_time.isoformat()
                    }
            else:
                # Remove expired entry
                print(f"[Cache] Expired cache for URL: {url}")
                del self.cache_index[url_hash]
                self._save_cache_index()
        
        return None
    
    def save_to_cache(self, url, job_id, txt_path, srt_path, vtt_path, metadata):
        """Save result to cache"""
        url_hash = self._get_url_hash(url)
        
        self.cache_index[url_hash] = {
            'url': url,
            'job_id': job_id,
            'txt_path': str(txt_path),
            'srt_path': str(srt_path),
            'vtt_path': str(vtt_path),
            'metadata': metadata,
            'timestamp': datetime.now().isoformat()
        }
        
        self._save_cache_index()
        print(f"[Cache] Saved result for URL: {url}")
    
    def clean_expired_cache(self):
        """Remove expired cache entries"""
        current_time = datetime.now()
        expired_entries = []
        
        for url_hash, entry in self.cache_index.items():
            cached_time = datetime.fromisoformat(entry['timestamp'])
            if current_time - cached_time > timedelta(days=self.expire_days):
                expired_entries.append(url_hash)
        
        for url_hash in expired_entries:
            del self.cache_index[url_hash]
        
        if expired_entries:
            self._save_cache_index()
            print(f"[Cache] Cleaned {len(expired_entries)} expired entries")
    
    def get_cache_stats(self):
        """Get cache statistics"""
        total_entries = len(self.cache_index)
        total_size = 0
        
        for entry in self.cache_index.values():
            for path_key in ['txt_path', 'srt_path', 'vtt_path']:
                if path_key in entry:
                    file_path = Path(entry[path_key])
                    if file_path.exists():
                        total_size += file_path.stat().st_size
        
        return {
            'total_entries': total_entries,
            'total_size_mb': total_size / (1024 * 1024),
            'expire_days': self.expire_days
        }