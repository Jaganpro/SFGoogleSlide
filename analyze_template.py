"""
Quick script to analyze template slides
"""
from generate_slides_oauth import get_oauth_credentials
from googleapiclient.discovery import build
import slide_manager
import config

# Authenticate
creds = get_oauth_credentials()
slides_service = build('slides', 'v1', credentials=creds)

# Get slides
print("\n" + "="*70)
print("TEMPLATE ANALYSIS")
print("="*70 + "\n")
print(f"Template ID: {config.TEMPLATE_PRESENTATION_ID}\n")

slides = slide_manager.get_slides_with_metadata(slides_service, config.TEMPLATE_PRESENTATION_ID)

print(f"\nFound {len(slides)} slide(s):\n")

for slide in slides:
    print(f"Slide {slide['index'] + 1}:")
    print(f"  Title: {slide['title'] or '(no title)'}")
    print(f"  Notes: {slide['notes'][:100] if slide['notes'] else '(none)'}")
    print(f"  Metadata: {slide['metadata']}")
    print()
