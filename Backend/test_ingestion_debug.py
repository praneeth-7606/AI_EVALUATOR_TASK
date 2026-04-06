import json
import sys
import os

# Add backend to path
sys.path.append(os.path.abspath("c:/Users/VH0000547/Downloads/AI_WORK/backend"))

from app.services.ingestion import IngestionService
from app.models.transcript import TranscriptInput

def test_ingestion():
    service = IngestionService()
    file_path = "c:/Users/VH0000547/Downloads/AI_WORK/backend/data/test_subset.json"
    
    with open(file_path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    
    try:
        normalized = service._normalize_payload(payload, "test_subset.json")
        print("Normalized Payload:")
        print(json.dumps(normalized, indent=2))
        
        input_obj = TranscriptInput.model_validate(normalized)
        print("\nTranscriptInput validated successfully.")
        print(f"Num messages: {len(input_obj.messages)}")
    except Exception as e:
        print(f"\nError during ingestion: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_ingestion()
