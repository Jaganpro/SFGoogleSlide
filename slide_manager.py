"""
Dynamic Slide Management Module for Google Slides

This module provides functions to:
- Analyze slides with metadata from speaker notes
- Delete slides based on conditions
- Duplicate slides with different data
- Reorder and manage slide positioning
"""

import re
from googleapiclient.errors import HttpError


# ============================================================================
# SLIDE ANALYSIS AND METADATA EXTRACTION
# ============================================================================

def get_slides_with_metadata(slides_service, presentation_id):
    """
    Get all slides with comprehensive metadata including titles, notes, and parsed directives.

    Args:
        slides_service: Authenticated Google Slides API service
        presentation_id (str): The ID of the presentation

    Returns:
        list: List of slide dictionaries with metadata:
            - index: Slide position (0-based)
            - objectId: Unique slide identifier
            - title: Extracted slide title
            - notes: Speaker notes text
            - metadata: Parsed directives from notes (@tag:, @duplicate:, etc.)
            - slideProperties: Raw slide properties
            - pageElements: All elements on the slide
    """
    try:
        presentation = slides_service.presentations().get(
            presentationId=presentation_id
        ).execute()

        slides = presentation.get('slides', [])
        slide_info = []

        for index, slide in enumerate(slides):
            slide_data = {
                'index': index,
                'objectId': slide['objectId'],
                'slideProperties': slide.get('slideProperties', {}),
                'pageElements': slide.get('pageElements', []),
                'title': extract_slide_title(slide),
                'notes': extract_speaker_notes(slide),
                'metadata': {}
            }

            # Parse metadata from notes
            if slide_data['notes']:
                slide_data['metadata'] = parse_metadata_from_notes(slide_data['notes'])

            slide_info.append(slide_data)

        print(f"✓ Analyzed {len(slide_info)} slide(s)")
        return slide_info

    except HttpError as error:
        print(f"✗ Error getting slides: {error}")
        raise


def extract_slide_title(slide):
    """
    Extract the title text from a slide.
    Looks for TITLE placeholder or first non-placeholder text shape.

    Args:
        slide (dict): Slide object from API

    Returns:
        str: Slide title or None if not found
    """
    for element in slide.get('pageElements', []):
        if 'shape' not in element:
            continue

        shape = element['shape']

        # Check if this is a title placeholder
        if shape.get('placeholder', {}).get('type') == 'TITLE':
            return extract_text_from_shape(shape)

        # Check if this is a CENTERED_TITLE
        if shape.get('placeholder', {}).get('type') == 'CENTERED_TITLE':
            return extract_text_from_shape(shape)

    # Fallback: get first text shape that's not a placeholder variable
    for element in slide.get('pageElements', []):
        if 'shape' in element:
            shape = element['shape']
            if 'text' in shape:
                text = extract_text_from_shape(shape)
                # Skip placeholder variables like {{Title}}
                if text and not text.startswith('{{'):
                    return text

    return None


def extract_text_from_shape(shape):
    """
    Extract text content from a shape element.

    Args:
        shape (dict): Shape object from API

    Returns:
        str: Concatenated text content
    """
    text_elements = shape.get('text', {}).get('textElements', [])
    text_content = []

    for element in text_elements:
        if 'textRun' in element:
            text_content.append(element['textRun'].get('content', ''))

    return ''.join(text_content).strip()


def extract_speaker_notes(slide):
    """
    Extract speaker notes text from a slide.

    Args:
        slide (dict): Slide object from API

    Returns:
        str: Speaker notes text or None if not found
    """
    slide_properties = slide.get('slideProperties', {})
    notes_page = slide_properties.get('notesPage', {})

    if not notes_page:
        return None

    # Look for the speaker notes shape (BODY placeholder in notes page)
    for element in notes_page.get('pageElements', []):
        if 'shape' not in element:
            continue

        shape = element['shape']
        if shape.get('placeholder', {}).get('type') == 'BODY':
            return extract_text_from_shape(shape)

    return None


def parse_metadata_from_notes(notes):
    """
    Parse structured metadata from speaker notes.

    Supported directives (case-insensitive):
    - @tag:value - Categorization tag
    - @duplicate:N - Number of times to duplicate this slide
    - @order:N - Custom sort order
    - @include - Explicitly include this slide
    - @exclude - Explicitly exclude this slide
    - @condition:key - Include only if key exists in data

    Args:
        notes (str): Speaker notes text

    Returns:
        dict: Parsed metadata directives
    """
    if not notes:
        return {}

    metadata = {}
    lines = notes.split('\n')

    for line in lines:
        line = line.strip()

        if not line.startswith('@'):
            continue

        # Remove @ prefix
        directive = line[1:]

        if ':' in directive:
            # Key:value directive
            key, value = directive.split(':', 1)
            key = key.strip().lower()
            value = value.strip()

            # Convert numeric values
            if value.isdigit():
                value = int(value)

            metadata[key] = value
        else:
            # Boolean flag directive
            metadata[directive.lower()] = True

    return metadata


# ============================================================================
# SLIDE DELETION
# ============================================================================

def delete_slides(slides_service, presentation_id, slide_ids_to_delete):
    """
    Delete one or more slides from a presentation.

    Args:
        slides_service: Authenticated Google Slides API service
        presentation_id (str): The presentation ID
        slide_ids_to_delete (list): List of slide objectIds to delete

    Returns:
        Response from batchUpdate or None if no slides to delete
    """
    if not slide_ids_to_delete:
        print("  No slides to delete")
        return None

    # Build delete requests
    requests = []
    for slide_id in slide_ids_to_delete:
        requests.append({
            'deleteObject': {
                'objectId': slide_id
            }
        })

    try:
        response = slides_service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={'requests': requests}
        ).execute()

        print(f"✓ Deleted {len(slide_ids_to_delete)} slide(s)")
        return response

    except HttpError as error:
        print(f"✗ Error deleting slides: {error}")
        raise


def delete_slides_by_condition(slides_service, presentation_id, condition_func):
    """
    Delete slides that match a condition function.

    Args:
        slides_service: Authenticated Google Slides API service
        presentation_id (str): The presentation ID
        condition_func (callable): Function that takes a slide dict and returns bool

    Returns:
        Response from batchUpdate

    Example:
        # Delete slides with @exclude in notes
        delete_slides_by_condition(
            service, pres_id,
            lambda slide: slide['metadata'].get('exclude', False)
        )
    """
    slides = get_slides_with_metadata(slides_service, presentation_id)
    slides_to_delete = [
        slide['objectId']
        for slide in slides
        if condition_func(slide)
    ]

    return delete_slides(slides_service, presentation_id, slides_to_delete)


# ============================================================================
# SLIDE DUPLICATION
# ============================================================================

def duplicate_slide(slides_service, presentation_id, slide_id, insertion_index=None):
    """
    Duplicate a single slide.

    Args:
        slides_service: Authenticated Google Slides API service
        presentation_id (str): The presentation ID
        slide_id (str): The objectId of the slide to duplicate
        insertion_index (int, optional): Position to insert (None = after original)

    Returns:
        str: The objectId of the newly created slide
    """
    request = {
        'duplicateObject': {
            'objectId': slide_id
        }
    }

    try:
        response = slides_service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={'requests': [request]}
        ).execute()

        # Extract the new slide ID from response
        new_slide_id = response['replies'][0]['duplicateObject']['objectId']

        # Optionally move to specific position
        if insertion_index is not None:
            move_slide(slides_service, presentation_id, new_slide_id, insertion_index)

        return new_slide_id

    except HttpError as error:
        print(f"✗ Error duplicating slide: {error}")
        raise


def duplicate_slide_multiple_times(slides_service, presentation_id, slide_id,
                                   count, data_list=None):
    """
    Duplicate a slide multiple times, optionally with different data for each.

    Args:
        slides_service: Authenticated Google Slides API service
        presentation_id (str): The presentation ID
        slide_id (str): The objectId of the slide to duplicate
        count (int): Number of duplicates to create
        data_list (list, optional): List of data dicts for text replacement
                                   (one dict per duplicate)

    Returns:
        list: List of new slide IDs
    """
    new_slide_ids = []

    for i in range(count):
        # Duplicate the slide
        new_slide_id = duplicate_slide(slides_service, presentation_id, slide_id)
        new_slide_ids.append(new_slide_id)

        # Replace text if data provided
        if data_list and i < len(data_list):
            replace_text_in_slide(
                slides_service,
                presentation_id,
                new_slide_id,
                data_list[i]
            )

    print(f"✓ Created {len(new_slide_ids)} duplicate slide(s)")
    return new_slide_ids


def replace_text_in_slide(slides_service, presentation_id, slide_id, replacements):
    """
    Replace text placeholders within a specific slide only.

    Args:
        slides_service: Authenticated Google Slides API service
        presentation_id (str): The presentation ID
        slide_id (str): The objectId of the slide to modify
        replacements (dict): Placeholder name -> replacement value mapping

    Returns:
        Response from batchUpdate
    """
    if not replacements:
        return None

    requests = []
    for placeholder, value in replacements.items():
        requests.append({
            'replaceAllText': {
                'containsText': {
                    'text': f'{{{{{placeholder}}}}}',
                    'matchCase': True
                },
                'replaceText': str(value),
                'pageObjectIds': [slide_id]  # Limit to this slide only
            }
        })

    try:
        response = slides_service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={'requests': requests}
        ).execute()
        return response
    except HttpError as error:
        print(f"✗ Error replacing text in slide: {error}")
        raise


# ============================================================================
# SLIDE POSITIONING AND ORDERING
# ============================================================================

def move_slide(slides_service, presentation_id, slide_id, target_index):
    """
    Move a slide to a specific position.

    Args:
        slides_service: Authenticated Google Slides API service
        presentation_id (str): The presentation ID
        slide_id (str): The objectId of the slide to move
        target_index (int): Zero-based index where slide should be positioned

    Returns:
        Response from batchUpdate
    """
    request = {
        'updateSlidesPosition': {
            'slideObjectIds': [slide_id],
            'insertionIndex': target_index
        }
    }

    try:
        response = slides_service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={'requests': [request]}
        ).execute()
        return response

    except HttpError as error:
        print(f"✗ Error moving slide: {error}")
        raise


# ============================================================================
# SLIDE FILTERING AND SELECTION
# ============================================================================

def filter_slides_by_tags(slides, include_tags=None, exclude_tags=None):
    """
    Filter slides based on tag metadata.

    Args:
        slides (list): List of slide dicts from get_slides_with_metadata()
        include_tags (list, optional): Only include slides with these tags
        exclude_tags (list, optional): Exclude slides with these tags

    Returns:
        tuple: (slides_to_keep, slides_to_delete)
    """
    slides_to_keep = []
    slides_to_delete = []

    for slide in slides:
        # Get tags from metadata
        tag_value = slide['metadata'].get('tag', '')
        if isinstance(tag_value, str):
            slide_tags = [t.strip() for t in tag_value.split(',') if t.strip()]
        else:
            slide_tags = []

        # Check exclusion first
        if exclude_tags:
            if any(tag in exclude_tags for tag in slide_tags):
                slides_to_delete.append(slide)
                continue

        # Check inclusion (if specified, must match)
        if include_tags:
            if any(tag in include_tags for tag in slide_tags):
                slides_to_keep.append(slide)
            else:
                slides_to_delete.append(slide)
        else:
            # No inclusion filter, keep the slide
            slides_to_keep.append(slide)

    return slides_to_keep, slides_to_delete


def find_slides_by_title_pattern(slides, pattern):
    """
    Find slides with titles matching a regex pattern.

    Args:
        slides (list): List of slide dicts from get_slides_with_metadata()
        pattern (str): Regular expression pattern

    Returns:
        list: Matching slides
    """
    regex = re.compile(pattern, re.IGNORECASE)
    return [
        slide for slide in slides
        if slide['title'] and regex.search(slide['title'])
    ]


def find_slides_with_metadata_key(slides, key, value=None):
    """
    Find slides that have a specific metadata key, optionally with a specific value.

    Args:
        slides (list): List of slide dicts from get_slides_with_metadata()
        key (str): Metadata key to look for
        value (optional): If specified, only match if metadata[key] == value

    Returns:
        list: Matching slides
    """
    matching = []
    for slide in slides:
        if key in slide['metadata']:
            if value is None or slide['metadata'][key] == value:
                matching.append(slide)
    return matching
