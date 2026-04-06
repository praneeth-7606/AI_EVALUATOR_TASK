import json
import sys
import argparse
import requests

def print_evaluation(data):
    print(f"\n{'='*50}")
    print(f" SESSION: {data['session_id']} ({data['source']})")
    print(f"{'='*50}")
    
    scores = data['scores']
    print(f"\nSCORES:")
    print(f"  Clarity:    {scores['clarity_score']}/10")
    print(f"  Efficiency: {scores['efficiency_score']}/10")
    print(f"  Validation: {scores['validation_score']}/10")
    print(f"  OVERALL:    {scores['overall_score']}/10")
    
    print(f"\nINSIGHTS:")
    print("  Strengths:")
    for s in data['insights']['strengths']:
        print(f"    + {s}")
    print("  Weaknesses:")
    for w in data['insights']['weaknesses']:
        print(f"    - {w}")
    print("  Improvements:")
    for i in data['insights']['improvements']:
        print(f"    * {i}")
    
    print(f"\nSCORING NOTES:")
    for note in scores['scoring_notes']:
        print(f"  - {note}")
    print(f"{'='*50}\n")

def print_comparison(data):
    print(f"\n{'#'*50}")
    print(f" MULTI-SESSION COMPARISON REPORT")
    print(f"{'#'*50}")
    
    comp = data['comparison']
    print(f"\nAGGREGATED AVERAGES:")
    print(f"  Avg Clarity:    {comp['average_clarity']}/10")
    print(f"  Avg Efficiency: {comp['average_efficiency']}/10")
    print(f"  Avg Validation: {comp['average_validation']}/10")
    print(f"  AVG OVERALL:    {comp['average_overall']}/10")
    
    print(f"\nBEST SESSION: {comp['best_session_id']}")
    
    print(f"\nTREND NOTES:")
    for note in comp['trend_notes']:
        print(f"  - {note}")
    print(f"{'#'*50}\n")

def main():
    parser = argparse.ArgumentParser(description="AI Workflow Evaluator CLI")
    parser.add_argument("files", nargs="+", help="Path to one or more transcript JSON files")
    parser.add_argument("--url", default="http://localhost:8000", help="Backend API URL")
    
    args = parser.parse_args()
    
    if len(args.files) == 1:
        # Single evaluation
        file_path = args.files[0]
        try:
            with open(file_path, "rb") as f:
                response = requests.post(f"{args.url}/evaluate", files={"file": f})
                response.raise_for_status()
                print_evaluation(response.json())
        except Exception as e:
            print(f"Error evaluating {file_path}: {e}")
            sys.exit(1)
    else:
        # Comparison
        files_payload = []
        for file_path in args.files:
            try:
                files_payload.append(("files", open(file_path, "rb")))
            except Exception as e:
                print(f"Error opening {file_path}: {e}")
        
        try:
            response = requests.post(f"{args.url}/compare", files=files_payload)
            response.raise_for_status()
            data = response.json()
            for eval_data in data['evaluations']:
                print_evaluation(eval_data)
            print_comparison(data)
        except Exception as e:
            print(f"Error comparing transcripts: {e}")
            sys.exit(1)
        finally:
            for _, f in files_payload:
                f.close()

if __name__ == "__main__":
    main()
