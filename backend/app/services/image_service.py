from __future__ import annotations
import os
import shutil
import requests
from fastapi import UploadFile, HTTPException

class ImageService:
    def __init__(self, static_dir: str = "static/images"):
        self.static_dir = static_dir
        os.makedirs(self.static_dir, exist_ok=True)

    def save_upload(self, file: UploadFile, recipe_id: int) -> str:
        file_extension = os.path.splitext(file.filename)[1]
        file_name = f"recipe_{recipe_id}{file_extension}"
        file_path = os.path.join(self.static_dir, file_name)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        return f"/{self.static_dir}/{file_name}"

    def download_from_url(self, url: str, recipe_id: int) -> str:
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept": "image/*,*/*;q=0.8",
            "Referer": url
        }
        try:
            resp = requests.get(url, headers=headers, timeout=10, stream=True)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to fetch image: {e}")
            
        if resp.status_code != 200:
            raise HTTPException(status_code=resp.status_code, detail="Failed to fetch image")
            
        content_type = resp.headers.get("Content-Type", "")
        ext = ".jpg"
        if "png" in content_type:
            ext = ".png"
        elif "jpeg" in content_type or "jpg" in content_type:
            ext = ".jpg"
        elif "webp" in content_type:
            ext = ".webp"
            
        file_name = f"recipe_{recipe_id}_{int(os.path.getmtime(__file__))}{ext}" # Note: __file__ here might be different
        # Better use time.time()
        import time
        file_name = f"recipe_{recipe_id}_{int(time.time())}{ext}"
        
        file_path = os.path.join(self.static_dir, file_name)
        
        with open(file_path, "wb") as f:
            for chunk in resp.iter_content(8192):
                if chunk:
                    f.write(chunk)
                    
        return f"/{self.static_dir}/{file_name}"
