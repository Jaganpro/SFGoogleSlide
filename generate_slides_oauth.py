"""
Google Slides Generator - OAuth2 Version (for Personal Google Accounts)

This version uses OAuth2 authentication, which means:
- Files are created in YOUR Google Drive (not service account's Drive)
- Uses YOUR storage quota
- You'll authorize once, then it remembers you

DYNAMIC SLIDE MANAGEMENT:
For advanced features (conditional slides, duplication, filtering), see:
- slide_manager.py - Core slide management functions
- generate_dynamic_example.py - Example implementation
- example_dynamic_config.json - Configuration template
"""

import json
import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import config

# Import slide management functions (optional - for advanced features)
try:
    import slide_manager
    SLIDE_MANAGER_AVAILABLE = True
except ImportError:
    SLIDE_MANAGER_AVAILABLE = False


# If modifying these scopes, delete the file token.pickle
SCOPES = [
    'https://www.googleapis.com/auth/presentations',
    'https://www.googleapis.com/auth/drive',  # Changed from drive.file to access existing templates
]


def get_oauth_credentials():
    """
    Get OAuth2 credentials. Will prompt for login on first run,
    then save credentials to token.pickle for future use.
    """
    creds = None

    # Check if we have saved credentials
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)

    # If no valid credentials, let user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired credentials...")
            creds.refresh(Request())
        else:
            # Try enterprise credentials first, fall back to old credentials
            creds_file = 'oauth_credentials_enterprise.json'
            if not os.path.exists(creds_file):
                creds_file = 'oauth_credentials.json'

            if not os.path.exists(creds_file):
                print("\n" + "="*60)
                print("❌ ERROR: OAuth credentials not found!")
                print("="*60)
                print("\nYou need to download OAuth credentials from Google Cloud Console:")
                print("\n1. Go to: https://console.cloud.google.com/apis/credentials")
                print("2. Click '+ CREATE CREDENTIALS' → 'OAuth client ID'")
                print("3. Application type: 'Desktop app'")
                print("4. Name it: 'Slides Generator OAuth'")
                print("5. Click 'CREATE'")
                print("6. Click 'DOWNLOAD JSON'")
                print("7. Save it as 'oauth_credentials_enterprise.json' in this folder")
                print("\nThen run this script again!")
                print("="*60)
                raise FileNotFoundError("OAuth credentials not found")

            print("\n" + "="*60)
            print("First time OAuth setup - You need to authorize the app")
            print("="*60)
            print(f"\n🔐 Using credentials: {creds_file}")
            print("\n🌐 A browser window will open...")
            print("1. Choose your Google account (jvalaiyapathy@appdev.it.salesforce.com)")
            print("2. Click 'Advanced' if you see a warning")
            print("3. Click 'Go to Slides Generator (unsafe)' - it's your own app!")
            print("4. Click 'Allow' to grant permissions")
            print("5. The authorization will be saved for future use\n")

            flow = InstalledAppFlow.from_client_secrets_file(creds_file, SCOPES)
            creds = flow.run_local_server(port=0)

        # Save credentials for next run
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)

        print("✅ Successfully authenticated!")

    return creds


def copy_template(drive_service, template_id, new_title):
    """Copy a Google Slides template to create a new presentation"""
    try:
        copied_file = drive_service.files().copy(
            fileId=template_id,
            body={'name': new_title}
        ).execute()

        presentation_id = copied_file['id']
        presentation_url = f"https://docs.google.com/presentation/d/{presentation_id}"

        print(f"✓ Created new presentation: '{new_title}'")
        print(f"  ID: {presentation_id}")
        print(f"  URL: {presentation_url}")

        return presentation_id

    except HttpError as error:
        if error.resp.status == 404:
            print(f"✗ Error: Template not found with ID '{template_id}'")
            print("  Make sure the template ID is correct and you have access to it")
        else:
            print(f"✗ Error copying template: {error}")
        raise


def replace_text_placeholders(slides_service, presentation_id, replacements):
    """Replace text placeholders in the presentation"""
    if not replacements:
        print("  No text replacements provided, skipping...")
        return

    requests = []
    for placeholder, value in replacements.items():
        requests.append({
            'replaceAllText': {
                'containsText': {
                    'text': f'{{{{{placeholder}}}}}',
                    'matchCase': True
                },
                'replaceText': str(value)
            }
        })

    try:
        response = slides_service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={'requests': requests}
        ).execute()

        print(f"✓ Replaced {len(replacements)} text placeholder(s):")
        for placeholder, value in replacements.items():
            print(f"    {{{{{placeholder}}}}} → {value}")

        return response

    except HttpError as error:
        print(f"✗ Error replacing text: {error}")
        raise


def get_slide_ids(slides_service, presentation_id):
    """Get the list of slide IDs from a presentation"""
    try:
        presentation = slides_service.presentations().get(
            presentationId=presentation_id
        ).execute()

        slides = presentation.get('slides', [])
        slide_ids = [slide['objectId'] for slide in slides]

        print(f"✓ Found {len(slide_ids)} slide(s) in presentation")
        return slide_ids

    except HttpError as error:
        print(f"✗ Error getting slide IDs: {error}")
        raise


def insert_image_from_url(slides_service, presentation_id, slide_id, image_url,
                          x=None, y=None, width=None, height=None):
    """Insert an image from a URL into a specific slide"""
    x = x or config.DEFAULT_IMAGE_X
    y = y or config.DEFAULT_IMAGE_Y
    width = width or config.DEFAULT_IMAGE_WIDTH
    height = height or config.DEFAULT_IMAGE_HEIGHT

    request = {
        'createImage': {
            'url': image_url,
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'height': {'magnitude': height, 'unit': 'EMU'},
                    'width': {'magnitude': width, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1,
                    'scaleY': 1,
                    'translateX': x,
                    'translateY': y,
                    'unit': 'EMU'
                }
            }
        }
    }

    try:
        response = slides_service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={'requests': [request]}
        ).execute()

        print(f"✓ Inserted image from URL into slide")
        print(f"    URL: {image_url}")
        print(f"    Position: ({x/914400:.2f}\", {y/914400:.2f}\") Size: ({width/914400:.2f}\" x {height/914400:.2f}\")")

        return response

    except HttpError as error:
        print(f"✗ Error inserting image: {error}")
        raise


def generate_presentation(template_id, title, text_replacements=None, images=None):
    """Main function to generate a complete presentation using OAuth2"""
    print("\n" + "="*60)
    print("Google Slides Generator (OAuth2)")
    print("="*60 + "\n")

    # Authenticate with OAuth2
    print("🔐 Authenticating...")
    creds = get_oauth_credentials()

    # Build services
    slides_service = build('slides', 'v1', credentials=creds)
    drive_service = build('drive', 'v3', credentials=creds)
    print("✓ Connected to Google APIs\n")

    # Copy template
    print("📋 Copying template...")
    presentation_id = copy_template(drive_service, template_id, title)

    # Replace text
    if text_replacements:
        print("\n✏️  Replacing text placeholders...")
        replace_text_placeholders(slides_service, presentation_id, text_replacements)

    # Insert images
    if images:
        print("\n🖼️  Inserting images...")
        slide_ids = get_slide_ids(slides_service, presentation_id)

        for i, img in enumerate(images):
            slide_index = img.get('slide_index', 0)

            if slide_index >= len(slide_ids):
                print(f"  ⚠️  Warning: Slide index {slide_index} out of range, skipping image {i+1}")
                continue

            insert_image_from_url(
                slides_service,
                presentation_id,
                slide_ids[slide_index],
                img['url'],
                x=img.get('x'),
                y=img.get('y'),
                width=img.get('width'),
                height=img.get('height')
            )

    # Done!
    print("\n" + "="*60)
    print("✨ Presentation generated successfully!")
    print(f"🔗 View at: https://docs.google.com/presentation/d/{presentation_id}")
    print("="*60 + "\n")

    return presentation_id


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    """Example usage with OAuth2 authentication"""

    # Check if template ID is configured
    if not config.TEMPLATE_PRESENTATION_ID:
        print("❌ Error: TEMPLATE_PRESENTATION_ID not set in .env file")
        print("\nPlease:")
        print("1. Copy .env.example to .env")
        print("2. Add your template presentation ID")
        print("3. Run this script again")
        exit(1)

    # Example data - MUST match YOUR template placeholders exactly (case-sensitive!)
    text_replacements = {
        'Title': 'Q4 Business Review',
        'Subtitle': 'Sales & Growth Report',
        'Name': 'John Doe',
        'Name.Title': 'Senior Vice President',
        'Name.Contact': 'john.doe@company.com'
    }

    # Optional: Add images
    images = [
        {
            'url': 'https://via.placeholder.com/800x600.png?text=Sample+Chart',
            'slide_index': 1,
        }
    ]

    # Generate the presentation
    from datetime import datetime
    presentation_id = generate_presentation(
        template_id=config.TEMPLATE_PRESENTATION_ID,
        title=f"Generated Presentation - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        text_replacements=text_replacements,
        images=[]  # Set to [] to skip images, or use 'images' variable above
    )


# ============================================================================
# ADVANCED: DYNAMIC SLIDE MANAGEMENT
# ============================================================================
"""
This script provides basic presentation generation with text replacement.

For ADVANCED features like:
- Conditional slide inclusion/exclusion based on data
- Automatic slide duplication with different data per copy
- Tag-based slide filtering
- Dynamic slide ordering

Use the dynamic presentation generator instead:

    python generate_dynamic_example.py

Configuration example:
    See example_dynamic_config.json for full configuration options

Quick example of slide_manager usage:
    from slide_manager import get_slides_with_metadata, duplicate_slide_multiple_times

    slides = get_slides_with_metadata(slides_service, presentation_id)
    for slide in slides:
        if slide['metadata'].get('duplicate'):
            count = slide['metadata'].get('duplicate', 1)
            duplicate_slide_multiple_times(slides_service, presentation_id,
                                          slide['objectId'], count, data_list)

Documentation:
    - slide_manager.py - All slide management functions with docstrings
    - example_dynamic_config.json - Comprehensive configuration example
    - generate_dynamic_example.py - Full working example
"""
