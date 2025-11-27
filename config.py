"""
Configuration settings for Google Slides Generator
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Google Cloud Credentials
SERVICE_ACCOUNT_FILE = os.getenv('SERVICE_ACCOUNT_FILE', 'service-account-key.json')

# Template Configuration
TEMPLATE_PRESENTATION_ID = os.getenv('TEMPLATE_PRESENTATION_ID', '')

# Google API Scopes
SCOPES = [
    'https://www.googleapis.com/auth/presentations',  # Read/write presentations
    'https://www.googleapis.com/auth/drive',          # Access Google Drive files
]

# Presentation Settings
DEFAULT_PRESENTATION_NAME = 'Generated Presentation'

# Image positioning defaults (in EMU units: 914,400 EMU = 1 inch)
DEFAULT_IMAGE_WIDTH = 4000000   # ~4.4 inches
DEFAULT_IMAGE_HEIGHT = 3000000  # ~3.3 inches
DEFAULT_IMAGE_X = 1000000       # ~1.1 inches from left
DEFAULT_IMAGE_Y = 1500000       # ~1.6 inches from top
