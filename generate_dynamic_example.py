"""
Dynamic Presentation Generator - Example Usage

This script demonstrates how to use the slide_manager module to create
dynamic presentations with conditional slide inclusion, duplication, and
data-driven content.

Usage:
    python generate_dynamic_example.py [config_file.json]

If no config file is specified, uses example_dynamic_config.json
"""

import json
import sys
from datetime import datetime
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import os
import pickle

# Import our slide management functions
import slide_manager
from generate_slides_oauth import get_oauth_credentials, copy_template


# Google API Scopes
SCOPES = [
    'https://www.googleapis.com/auth/presentations',
    'https://www.googleapis.com/auth/drive',
]


def load_config(config_file):
    """
    Load configuration from JSON file, filtering out comment fields.

    Args:
        config_file (str): Path to JSON config file

    Returns:
        dict: Parsed configuration
    """
    try:
        with open(config_file, 'r') as f:
            raw_config = json.load(f)

        # Filter out documentation fields (starting with _)
        config = {
            key: value
            for key, value in raw_config.items()
            if not key.startswith('_')
        }

        print(f"✓ Loaded configuration from: {config_file}")
        return config

    except FileNotFoundError:
        print(f"✗ Error: Config file not found: {config_file}")
        raise
    except json.JSONDecodeError as e:
        print(f"✗ Error: Invalid JSON in config file: {e}")
        raise


def generate_dynamic_presentation(config):
    """
    Generate a presentation using dynamic slide management.

    Args:
        config (dict): Configuration loaded from JSON

    Returns:
        str: The ID of the generated presentation
    """
    print("\n" + "="*70)
    print("DYNAMIC PRESENTATION GENERATOR")
    print("="*70 + "\n")

    # Step 1: Authenticate
    print("🔐 Authenticating...")
    creds = get_oauth_credentials()
    slides_service = build('slides', 'v1', credentials=creds)
    drive_service = build('drive', 'v3', credentials=creds)
    print("✓ Authentication successful\n")

    # Step 2: Copy template
    print("📋 Copying template...")
    template_id = config.get('template_id')
    if not template_id:
        raise ValueError("template_id not specified in config")

    title = config.get('presentation_title', f"Generated Presentation - {datetime.now().strftime('%Y-%m-%d')}")
    presentation_id = copy_template(drive_service, template_id, title)
    print()

    # Step 3: Analyze slides
    print("🔍 Analyzing template slides...")
    slides = slide_manager.get_slides_with_metadata(slides_service, presentation_id)
    print(f"  Found {len(slides)} slide(s) in template")

    # Print slide summary
    for slide in slides:
        tags = slide['metadata'].get('tag', 'none')
        print(f"    • Slide {slide['index']}: {slide['title'] or '(no title)'} [tags: {tags}]")
    print()

    # Step 4: Apply slide filters
    slide_filters = config.get('slide_filters', {})
    if slide_filters:
        print("🎯 Applying slide filters...")
        include_tags = slide_filters.get('include_tags', [])
        exclude_tags = slide_filters.get('exclude_tags', [])

        if include_tags:
            print(f"  Include tags: {include_tags}")
        if exclude_tags:
            print(f"  Exclude tags: {exclude_tags}")

        slides_to_keep, slides_to_delete = slide_manager.filter_slides_by_tags(
            slides, include_tags, exclude_tags
        )

        if slides_to_delete:
            delete_ids = [s['objectId'] for s in slides_to_delete]
            print(f"  Deleting {len(delete_ids)} slide(s)...")
            for slide in slides_to_delete:
                print(f"    ✗ Removing: {slide['title'] or 'Untitled'}")
            slide_manager.delete_slides(slides_service, presentation_id, delete_ids)

            # Update slides list
            slides = [s for s in slides if s['objectId'] not in delete_ids]
        else:
            print("  No slides to delete")
        print()

    # Step 5: Apply conditional inclusion
    conditions = config.get('conditions', {})
    if conditions:
        print("📊 Applying conditional inclusion...")
        slides_to_delete = []

        for slide in slides:
            condition_key = slide['metadata'].get('condition')
            if condition_key:
                include = conditions.get(condition_key, False)
                print(f"  Slide '{slide['title'] or 'Untitled'}' requires '{condition_key}': {include}")
                if not include:
                    slides_to_delete.append(slide['objectId'])

        if slides_to_delete:
            slide_manager.delete_slides(slides_service, presentation_id, slides_to_delete)
            slides = [s for s in slides if s['objectId'] not in slides_to_delete]
        else:
            print("  All conditional slides included")
        print()

    # Step 6: Handle slide duplications
    duplications = config.get('duplications', [])
    if duplications:
        print("📑 Handling slide duplications...")

        for dup_config in duplications:
            # Find slides to duplicate
            if 'match_title_pattern' in dup_config:
                pattern = dup_config['match_title_pattern']
                matching_slides = slide_manager.find_slides_by_title_pattern(slides, pattern)
                print(f"  Pattern '{pattern}': found {len(matching_slides)} slide(s)")

            elif 'match_metadata' in dup_config:
                metadata = dup_config['match_metadata']
                matching_slides = []
                for slide in slides:
                    if all(slide['metadata'].get(k) == v for k, v in metadata.items()):
                        matching_slides.append(slide)
                print(f"  Metadata {metadata}: found {len(matching_slides)} slide(s)")
            else:
                print("  ⚠️  Warning: No match criteria specified")
                continue

            # Duplicate each matching slide
            count = dup_config.get('count', 1)
            data_list = dup_config.get('data', [])

            for slide in matching_slides:
                print(f"  Duplicating '{slide['title'] or 'Untitled'}' {count} time(s)...")
                new_slide_ids = slide_manager.duplicate_slide_multiple_times(
                    slides_service,
                    presentation_id,
                    slide['objectId'],
                    count,
                    data_list
                )

                # Optionally delete the original template slide
                if config.get('advanced', {}).get('delete_template_slides', False):
                    print(f"    Deleting original template slide...")
                    slide_manager.delete_slides(slides_service, presentation_id, [slide['objectId']])
        print()

    # Step 7: Global text replacements
    text_replacements = config.get('text_replacements', {})
    if text_replacements:
        print("✏️  Applying global text replacements...")
        print(f"  Replacing {len(text_replacements)} placeholder(s)")

        requests = []
        for placeholder, value in text_replacements.items():
            requests.append({
                'replaceAllText': {
                    'containsText': {
                        'text': f'{{{{{placeholder}}}}}',
                        'matchCase': True
                    },
                    'replaceText': str(value)
                }
            })

        if requests:
            slides_service.presentations().batchUpdate(
                presentationId=presentation_id,
                body={'requests': requests}
            ).execute()
            print(f"✓ Replaced {len(text_replacements)} placeholder(s)")
        print()

    # Step 8: Reorder if needed
    if config.get('advanced', {}).get('reorder_by_metadata', False):
        print("↕️  Reordering slides by metadata...")
        # Refresh slides to get updated list
        slides = slide_manager.get_slides_with_metadata(slides_service, presentation_id)

        # Sort by @order metadata
        slides_with_order = [(s, s['metadata'].get('order', 999)) for s in slides]
        slides_with_order.sort(key=lambda x: x[1])

        # Build reorder requests
        requests = []
        for new_index, (slide, order) in enumerate(slides_with_order):
            if slide['index'] != new_index:
                requests.append({
                    'updateSlidesPosition': {
                        'slideObjectIds': [slide['objectId']],
                        'insertionIndex': new_index
                    }
                })

        if requests:
            slides_service.presentations().batchUpdate(
                presentationId=presentation_id,
                body={'requests': requests}
            ).execute()
            print(f"✓ Reordered {len(requests)} slide(s)")
        else:
            print("  No reordering needed")
        print()

    # Done!
    print("="*70)
    print("✨ Dynamic presentation generated successfully!")
    print(f"📊 Title: {title}")
    print(f"🔗 View at: https://docs.google.com/presentation/d/{presentation_id}")
    print("="*70 + "\n")

    return presentation_id


def main():
    """Main entry point"""
    # Get config file from command line or use default
    if len(sys.argv) > 1:
        config_file = sys.argv[1]
    else:
        config_file = 'example_dynamic_config.json'

    # Load configuration
    try:
        config = load_config(config_file)
    except Exception as e:
        print(f"\n❌ Failed to load configuration: {e}")
        print("\nUsage: python generate_dynamic_example.py [config_file.json]")
        sys.exit(1)

    # Generate presentation
    try:
        presentation_id = generate_dynamic_presentation(config)
        print(f"✅ Success! Presentation ID: {presentation_id}")
    except Exception as e:
        print(f"\n❌ Error generating presentation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
