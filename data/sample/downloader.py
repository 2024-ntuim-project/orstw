from google.cloud import firestore
import json
import os


def main():
    db = firestore.Client(database="production-schedule")
    doc_refs = db.collection("record")
    docs = doc_refs.stream()
    for doc in docs:
        filename = f"sample_{doc.id}.json"
        filepath = os.path.join(os.path.dirname(__file__), filename)
        with open(filepath, "w") as f:
            json.dump(doc.to_dict(), f, ensure_ascii=False)
    return


if __name__ == "__main__":
    main()
