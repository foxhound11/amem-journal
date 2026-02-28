import os
import json
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from litellm import completion

# Models for Pass 1: Bounding Content
class ContentBoundary(BaseModel):
    id: str = Field(description="A unique ID for this item in this chapter, e.g., 'concept_1'")
    type: Literal["concept", "exercise", "program_step"] = Field(description="The type of clinical or programmatic content found.")
    summary: str = Field(description="A one sentence summary of what this section contains.")
    extracted_text_chunk: str = Field(description="The complete, verbatim text block from the chapter that contains this concept/exercise.")

class ChapterBoundaries(BaseModel):
    items: List[ContentBoundary]

# Models for Pass 2: Canonical Items
class ConceptCard(BaseModel):
    title: str = Field(description="The canonical name of the psychological concept (e.g., 'Cognitive Distortion: Catastrophizing').")
    definition: str = Field(description="A plain language definition of the concept.")
    examples: List[str] = Field(default_factory=list, description="1-3 clear examples of the concept in action.")

class ExerciseCard(BaseModel):
    title: str = Field(description="The name of the exercise (e.g., 'Daily Thought Record').")
    objective: str = Field(description="What this exercise is trying to achieve.")
    steps: List[str] = Field(default_factory=list, description="Actionable steps the user should take to complete the exercise.")
    estimated_minutes: Optional[int] = Field(None, description="Estimated time to complete.")

from pipeline.prompts import BOUNDARIES_PROMPT, CONCEPT_PROMPT, EXERCISE_PROMPT

def detect_boundaries(chapter_text: str, model_name: str = "openrouter/openai/gpt-4o-mini") -> ChapterBoundaries:
    """Pass 1: Find where the useful concepts and exercises are within the chapter."""
    prompt = BOUNDARIES_PROMPT.format(chapter_text=chapter_text)
    
    response = completion(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_schema", "json_schema": {"name": "chapter_boundaries", "schema": ChapterBoundaries.model_json_schema()}}
    )
    
    result = json.loads(response.choices[0].message.content)
    return ChapterBoundaries(**result)

def extract_concept(text_chunk: str, summary: str, model_name: str = "openrouter/openai/gpt-4o-mini") -> ConceptCard:
    """Pass 2a: Extract a clean concept card from the matched text."""
    prompt = CONCEPT_PROMPT.format(summary=summary, text_chunk=text_chunk)
    
    response = completion(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_schema", "json_schema": {"name": "concept_card", "schema": ConceptCard.model_json_schema()}}
    )
    
    result = json.loads(response.choices[0].message.content)
    return ConceptCard(**result)

def extract_exercise(text_chunk: str, summary: str, model_name: str = "openrouter/openai/gpt-4o-mini") -> ExerciseCard:
    """Pass 2b: Extract a clean exercise card from the matched text."""
    prompt = EXERCISE_PROMPT.format(summary=summary, text_chunk=text_chunk)
    
    response = completion(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_schema", "json_schema": {"name": "exercise_card", "schema": ExerciseCard.model_json_schema()}}
    )
    
    result = json.loads(response.choices[0].message.content)
    return ExerciseCard(**result)


