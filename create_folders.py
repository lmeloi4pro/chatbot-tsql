#!/usr/bin/env python3
"""
Script to create necessary folders for the web interface.
"""

import os

# Define the folders to create
folders = [
    "chatbot-tsql/static/css",
    "chatbot-tsql/static/js",
    "chatbot-tsql/static/images",
    "chatbot-tsql/templates"
]

for folder in folders:
    try:
        os.makedirs(folder, exist_ok=True)
        print(f"✅ Created folder: {folder}")
    except Exception as e:
        print(f"❌ Failed to create folder {folder}: {e}")

print("\n📁 Folder structure created successfully!")