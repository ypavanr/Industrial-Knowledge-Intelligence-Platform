import argparse
import glob
import json
import os
import sys
import uuid
from collections import defaultdict

# Add backend to path to import router engine
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.document_router_service.app.router import DocumentRouterEngine

def print_confusion_matrix(cm, labels):
    print("\nConfusion Matrix (Actual \\ Predicted):")
    print(f"{'':>20}", end="")
    for label in labels:
        print(f"{label[:10]:>12}", end="")
    print()
    
    for actual in labels:
        print(f"{actual[:20]:>20}", end="")
        for predicted in labels:
            count = cm[actual][predicted]
            print(f"{count:>12}", end="")
        print()

def main():
    parser = argparse.ArgumentParser(description="Evaluate Document Intelligence Router")
    parser.add_argument("--corpus", type=str, required=True, help="Path to directory containing synthetic document JSONs and files")
    parser.add_argument("--config", type=str, default="services/document-router-service/app/config.yaml", help="Path to config.yaml")
    args = parser.parse_args()

    engine = DocumentRouterEngine(args.config)
    
    # Load corpus JSON files (assumed format: metadata.json files next to actual files, or a single dataset JSON)
    # The prompt implies a synthetic corpus: "synthetic_data/output" with known ground-truth `document_type`
    
    total = 0
    correct = 0
    below_threshold = 0
    below_threshold_samples = []
    
    cm = defaultdict(lambda: defaultdict(int))
    labels = set()
    
    confidence_correct = []
    confidence_incorrect = []

    # Find all JSON metadata files in corpus
    json_files = glob.glob(os.path.join(args.corpus, "**/*.json"), recursive=True)
    if not json_files:
        print(f"No JSON metadata files found in {args.corpus}. Create some for evaluation.")
        return

    print(f"Found {len(json_files)} documents to evaluate.")

    for json_path in json_files:
        try:
            with open(json_path, 'r') as f:
                data = json.load(f)
            
            ground_truth = data.get("document_type")
            if not ground_truth:
                continue
                
            labels.add(ground_truth)
            
            file_path = data.get("file_path")
            if not file_path or not os.path.exists(file_path):
                # Try to guess file path if relative
                file_path = os.path.join(os.path.dirname(json_path), os.path.basename(json_path).replace('.json', '.pdf'))
                if not os.path.exists(file_path):
                    continue

            total += 1
            filename = os.path.basename(file_path)
            
            # Run router
            result = engine.route_document(uuid.uuid4(), file_path, filename)
            
            predicted = result.document_type
            labels.add(predicted)
            
            cm[ground_truth][predicted] += 1
            
            if predicted == ground_truth:
                correct += 1
                confidence_correct.append(result.confidence)
            else:
                confidence_incorrect.append(result.confidence)
                
            if result.requires_llm_classification:
                below_threshold += 1
                if len(below_threshold_samples) < 5:
                    below_threshold_samples.append({
                        "file": filename,
                        "actual": ground_truth,
                        "predicted": predicted,
                        "confidence": result.confidence
                    })
                    
        except Exception as e:
            print(f"Error processing {json_path}: {e}")

    if total == 0:
        print("No valid documents with ground truth processed.")
        return

    accuracy = correct / total * 100
    
    print("\n" + "="*50)
    print("EVALUATION RESULTS")
    print("="*50)
    print(f"Total documents processed: {total}")
    print(f"Overall Accuracy: {accuracy:.2f}% ({correct}/{total})")
    
    label_list = sorted(list(labels))
    print_confusion_matrix(cm, label_list)
    
    print("\n--- Confidence Distribution ---")
    avg_conf_corr = sum(confidence_correct) / len(confidence_correct) if confidence_correct else 0
    avg_conf_incorr = sum(confidence_incorrect) / len(confidence_incorrect) if confidence_incorrect else 0
    print(f"Average confidence (correct): {avg_conf_corr:.2f}")
    print(f"Average confidence (incorrect): {avg_conf_incorr:.2f}")
    
    print("\n--- Threshold Analytics ---")
    print(f"Documents below threshold (LLM required): {below_threshold} ({below_threshold/total*100:.2f}%)")
    if below_threshold_samples:
        print("Sample documents below threshold:")
        for sample in below_threshold_samples:
            print(f"  - {sample['file']}: Actual '{sample['actual']}', Predicted '{sample['predicted']}' (Conf: {sample['confidence']})")

if __name__ == "__main__":
    main()
