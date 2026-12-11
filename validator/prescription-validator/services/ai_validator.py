import json
import os
import time
from typing import List, Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

class MedicineItem(BaseModel):
    name: str = Field(description="Medicine name")
    dosage: Optional[str] = Field(default=None, description="Strength/dosage e.g. 500mg")
    frequency: Optional[str] = Field(default=None, description="Frequency e.g. 1-0-1 or twice daily")
    duration: Optional[str] = Field(default=None, description="Duration e.g. 5 days")

class PrescriptionExtraction(BaseModel):
    is_valid_prescription: bool = Field(description="True only if document is a medical prescription")
    doctor_name: Optional[str] = None
    registration_number: Optional[str] = Field(default=None, description="Doctor medical council registration number")
    clinic_or_hospital: Optional[str] = None
    patient_name: Optional[str] = None
    patient_age: Optional[str] = None
    prescription_date: Optional[str] = Field(default=None, description="ISO format YYYY-MM-DD if readable, else null")
    medicines: List[MedicineItem] = Field(default_factory=list)
    has_signature_or_stamp: bool = False
    tampering_or_blur_detected: bool = False
    ai_issues: List[str] = Field(default_factory=list, description="List of visual, legibility, tampering, or clinical consistency issues")
    confidence_score: int = Field(description="0 to 100 confidence in readability, completeness, and authenticity")

PROMPT = """
Analyze this uploaded document carefully for medical prescription validation and authenticity checks.
1. Determine if it is a genuine medical prescription (not a selfie, receipt, blank page, or unrelated document).
2. Extract all doctor, clinic/hospital, registration number, patient, date, and medication details accurately.
3. Verify the presence of a doctor's handwritten/digital signature or official clinic/hospital stamp.
4. Inspect carefully for signs of digital tampering, font mismatches, cut-paste artifacts, extreme blur, altered dates/dosages, or clinically implausible dosages.
5. Assign a confidence_score from 0 to 100 based on legibility, completeness, and visual integrity.
Return strictly structured data matching the schema.
"""

def analyze_prescription(file_bytes: bytes, mime_type: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_google_ai_studio_api_key_here":
        raise RuntimeError("GEMINI_API_KEY is missing in your .env file. Get a free key from Google AI Studio.")

    client = genai.Client(api_key=api_key)

    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=[
                    PROMPT,
                    types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=PrescriptionExtraction,
                    temperature=0.1,
                ),
            )
            if response.parsed is not None:
                return response.parsed.model_dump()
            if response.text:
                data = json.loads(response.text)
                return PrescriptionExtraction(**data).model_dump()
            raise RuntimeError("Empty response received from Gemini API.")
        except Exception as e:
            if attempt == 0:
                time.sleep(2)
                continue
            raise RuntimeError(f"AI validation failed: {str(e)}")
