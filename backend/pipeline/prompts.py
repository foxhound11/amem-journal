BOUNDARIES_PROMPT = """
You are extracting structured content from a book or workbook. 
CRITICAL: DO NOT extract general definitions, background theory, or abstract overviews.

Your ONLY goal is to extract:
1. Actionable journaling exercises, worksheets, or reflection prompts.
2. Specific techniques or practices the reader is instructed to do.
3. Core structured milestones or chapter exercises.

If a paragraph is just explaining "Why this approach works" or providing background context, IGNORE IT completely. 
Only output bounding chunks for actual, tangible things the reader is supposed to DO or practice.

For each item you find, provide the full, verbatim text block from the chapter.
Extract the exact paragraphs from the text as `extracted_text_chunk`.

Chapter Text:
{chapter_text}
"""

CONCEPT_PROMPT = """
Based on the following text chunk which is about '{summary}', extract a highly detailed Concept Card.
This is not a generic glossary term. This should be a rich, comprehensive explanation of a specific technique or principle the user must understand to complete this section of the book.
Retain all the nuanced insight, specific criteria, and depth provided by the author. Do not condense it into a generic one-liner.

Text chunk:
{text_chunk}
"""

EXERCISE_PROMPT = """
Based on the following text chunk which is about '{summary}', extract a highly detailed, actionable Exercise.
This exercise will be shown to a user in a Journaling App for them to complete. 
Extract the actual, specific steps the user must take. 
Do not use generic steps like 'write down your feelings'. If the text says to 'List 3 things you observed today and reflect on each one', your steps must reflect that exact structural requirement.
Include all specific guidance, prompts, and evaluation criteria mentioned by the author.

Text chunk:
{text_chunk}
"""
