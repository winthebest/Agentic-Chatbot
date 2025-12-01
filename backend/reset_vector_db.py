"""
Script to reset vector database when embedding model changes.

Usage:
    python reset_vector_db.py

This will delete the existing ChromaDB collection and allow you to re-upload documents
with the new embedding model (BAAI/bge-m3).
"""
import shutil
from pathlib import Path

VECTOR_DB_PATH = Path("app/data/vector_db")

def reset_vector_db():
    """Reset the vector database by deleting the ChromaDB directory."""
    if VECTOR_DB_PATH.exists():
        print(f"⚠️  WARNING: This will delete all indexed documents!")
        print(f"   Path: {VECTOR_DB_PATH}")
        print(f"   You will need to re-upload all documents after reset.")
        print()
        
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() in ["yes", "y"]:
            try:
                shutil.rmtree(VECTOR_DB_PATH)
                print(f"✅ Successfully deleted vector database at {VECTOR_DB_PATH}")
                print("   You can now restart the server and re-upload documents.")
            except Exception as e:
                print(f"❌ Error deleting vector database: {e}")
        else:
            print("❌ Operation cancelled.")
    else:
        print(f"ℹ️  Vector database not found at {VECTOR_DB_PATH}")
        print("   No action needed.")

if __name__ == "__main__":
    reset_vector_db()

