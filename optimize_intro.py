#!/usr/bin/env python3
"""
Optimize intro.png for web delivery.
Reduces file size while maintaining visual quality.
"""
from PIL import Image
import os

img_path = 'frontend/src/imgs/intro.png'

if os.path.exists(img_path):
    print(f"Original file size: {os.path.getsize(img_path) / (1024*1024):.2f} MB")
    
    # Open and optimize
    img = Image.open(img_path)
    print(f"Image dimensions: {img.size}")
    
    # Convert to RGB if needed (removes alpha channel if present for better compression)
    if img.mode in ('RGBA', 'LA', 'P'):
        # Create white background
        bg = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        bg.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
        img = bg
    
    # Save with optimization
    img.save(
        img_path,
        'PNG',
        optimize=True,
        quality=95,
        compress_level=9
    )
    
    new_size = os.path.getsize(img_path) / (1024*1024)
    print(f"Optimized file size: {new_size:.2f} MB")
    print(f"✓ Image optimized successfully!")
else:
    print(f"Error: {img_path} not found")
